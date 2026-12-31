import httpx
import logging
import os
import re
import secrets
import threading
from collections import defaultdict
from contextlib import asynccontextmanager
from time import time
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import FastAPI, Header, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from indexer import SITE, MODEL, INDEX_VERSION, answer, index

TOKEN = os.environ["ADMIN_TOKEN"].strip()
if len(TOKEN) < 12:
    raise RuntimeError("Set ADMIN_TOKEN to at least 12 characters")


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def refresh():
    with connect() as db:
        site = db.execute("SELECT start FROM sites").fetchone()
        index(db, site["start"] if site and site["start"].startswith(SITE + "/") else SITE + "/")


def scheduled(stop):
    interval = float(os.getenv("RECRAWL_HOURS", "0"))
    while interval > 0 and not stop.wait(interval * 3600):
        try:
            refresh()
        except Exception as exc:
            logging.warning("Scheduled crawl failed: %s", type(exc).__name__)


@asynccontextmanager
async def lifespan(app):
    with connect() as db:
        db.execute("""
        CREATE EXTENSION IF NOT EXISTS vector;
        CREATE TABLE IF NOT EXISTS sites(id int PRIMARY KEY, start text, model text, checked timestamptz);
        CREATE TABLE IF NOT EXISTS pages(id serial PRIMARY KEY,url text UNIQUE,title text,digest text,
            expired boolean,updated timestamptz DEFAULT now());
        CREATE TABLE IF NOT EXISTS chunks(page int REFERENCES pages ON DELETE CASCADE,
            body text,hi text,embedding vector(512));
        CREATE TABLE IF NOT EXISTS conversations(id uuid PRIMARY KEY,created timestamptz DEFAULT now());
        CREATE TABLE IF NOT EXISTS messages(id serial PRIMARY KEY,conversation uuid REFERENCES conversations,
            question text,reply text,source text,created timestamptz DEFAULT now());
        CREATE TABLE IF NOT EXISTS leads(conversation uuid PRIMARY KEY REFERENCES conversations,
            name text,phone text,created timestamptz DEFAULT now());
        ALTER TABLE chunks ADD COLUMN IF NOT EXISTS anchor text DEFAULT '';
        ALTER TABLE messages ADD COLUMN IF NOT EXISTS sources text[];
        ALTER TABLE messages ADD COLUMN IF NOT EXISTS needs_callback boolean DEFAULT false;
        ALTER TABLE messages ADD COLUMN IF NOT EXISTS retrieval jsonb;
        """)
        seed = not db.execute("SELECT 1 FROM sites WHERE model=%s", (INDEX_VERSION,)).fetchone()
    if seed:
        try:
            refresh()
        except Exception as exc:
            logging.warning("Seed failed, retry in dashboard: %s", type(exc).__name__)
    stop = threading.Event()
    threading.Thread(target=scheduled, args=(stop,), daemon=True).start()
    yield
    stop.set()


app = FastAPI(lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[SITE]+os.getenv("EXTRA_ORIGINS","").split(","),
                   allow_methods=["GET","POST"], allow_headers=["Authorization","Content-Type"])


def admin(authorization: str = Header("")):
    if not secrets.compare_digest(authorization.encode(), ("Bearer " + TOKEN).encode()):
        raise HTTPException(401, "Check the staff access code.")


requests = defaultdict(int)
lock = threading.Lock()


def limit(request: Request):
    minute = int(time()/60)
    with lock:
        if minute not in requests:
            requests.clear()
            requests[minute] = 1
        ip = request.client.host
        requests[ip] += 1
        if requests[ip] > 30:
            raise HTTPException(429, "Please wait a minute and try again.")


class Crawl(BaseModel):
    url: str = Field(max_length=1000)


class Chat(BaseModel):
    question: str = Field(min_length=1, max_length=400, pattern=r"\S")
    conversation: UUID | None = None


class Lead(BaseModel):
    conversation: UUID
    name: str = Field(max_length=80, pattern=r"\S")
    phone: str = Field(max_length=25, pattern=r"^\+?[\d ()-]+$")


@app.get("/health")
def health():
    with connect() as db:
        return {"ok": True, "pages": db.execute("SELECT count(*) FROM pages").fetchone()["count"]}


@app.post("/crawl", dependencies=[Depends(admin)])
def crawl(data: Crawl):
    try:
        with connect() as db:
            return index(db, data.url.strip())
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception:
        raise HTTPException(502, "Import failed. Check the canonical URL, page access and model settings.")


@app.post("/chat", dependencies=[Depends(limit)])
def chat(data: Chat):
    cid = data.conversation or uuid4()
    with connect() as db:
        if data.conversation:
            if not db.execute("SELECT 1 FROM conversations WHERE id=%s", (cid,)).fetchone():
                raise HTTPException(404, "Please start a new chat.")
        else:
            db.execute("INSERT INTO conversations(id) VALUES(%s)", (cid,))
        trace = {}
        try:
            turns = db.execute("""SELECT question,reply FROM messages WHERE conversation=%s
                                  ORDER BY id DESC LIMIT 3""", (cid,)).fetchall()
            reply, sources, unresolved = answer(db, data.question, [x["question"] for x in reversed(turns)],
                                                trace,turns[0]["reply"] if turns else "")
        except (ValueError, KeyError, IndexError, TypeError, httpx.HTTPError) as exc:
            logging.warning("Chat service error: %s, status=%s", type(exc).__name__,
                            getattr(getattr(exc, "response", None), "status_code", None))
            trace["state"] = "service error"
            reply, sources, unresolved = "I’m having trouble responding. Please try again shortly.", [], False
        captured = db.execute("SELECT 1 FROM leads WHERE conversation=%s", (cid,)).fetchone()
        unresolved = bool(unresolved and not captured and trace.get("intent") in ("site","contact"))
        source = sources[0] if sources else None
        db.execute("INSERT INTO messages(conversation,question,reply,source,sources,needs_callback,retrieval) VALUES(%s,%s,%s,%s,%s,%s,%s)",
                   (cid, data.question, reply, source, sources, unresolved, Jsonb(trace)))
        return dict(conversation=cid, answer=reply, source=source, sources=sources, callback=unresolved,
                    intent=trace.get("intent"),language=trace.get("language"))


@app.post("/lead", dependencies=[Depends(limit)])
def lead(data: Lead):
    if not 7 <= len(re.sub(r"\D", "", data.phone)) <= 15:
        raise HTTPException(422, "Use a phone number with 7 to 15 digits.")
    with connect() as db:
        row = db.execute("""INSERT INTO leads(conversation,name,phone)
            SELECT %s,%s,%s WHERE (SELECT needs_callback AND retrieval->>'intent' IN ('site','contact')
              FROM messages WHERE conversation=%s ORDER BY id DESC LIMIT 1)
            ON CONFLICT DO NOTHING RETURNING created""",
            (data.conversation, data.name.strip(), data.phone.strip(), data.conversation)).fetchone()
        if not row:
            raise HTTPException(409, "No pending callback for this chat.")
        return {"saved": True}


@app.get("/retrieval/{message_id}", dependencies=[Depends(admin)])
def retrieval(message_id: int):
    with connect() as db:
        row = db.execute("SELECT retrieval FROM messages WHERE id=%s",(message_id,)).fetchone()
        if not row or not row["retrieval"]:
            raise HTTPException(404,"No retrieval record for this turn.")
        return row["retrieval"]


@app.get("/dashboard", dependencies=[Depends(admin)])
def dashboard():
    with connect() as db:
        return dict(site=db.execute("SELECT * FROM sites").fetchone(), origin=SITE, model=MODEL,
            pages=db.execute("""SELECT pages.*, count(chunks.page) AS chunks FROM pages
                LEFT JOIN chunks ON pages.id=chunks.page GROUP BY pages.id ORDER BY url""").fetchall(),
            chats=db.execute("""SELECT conversation, json_agg((to_jsonb(messages)-'retrieval') ||
                jsonb_build_object('has_trace',retrieval IS NOT NULL) ORDER BY id) AS turns
                FROM messages GROUP BY conversation ORDER BY max(id) DESC""").fetchall(),
            leads=db.execute("SELECT * FROM leads ORDER BY created DESC").fetchall())
