import os
import re
import hashlib
from collections import deque
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from defusedxml import ElementTree
from gemini import KEY, MODEL, CHAT, embed, explain, classify

SITE = os.environ["SITE_URL"].rstrip("/")
ORIGIN = os.environ.get("CRAWL_ORIGIN", SITE).rstrip("/")
INDEX_VERSION = MODEL + ":512:passages-v3"
TOP_K = 10
STOP = set("a an the to what are your our you do does it is how can i at in for on of about my me please tell have there get and any with much do accept offer price को का की के है हैं पर मैं में क्या आप आपके मुझे और कितने बजे".split())


def terms(text):
    return set(re.findall(r"[a-z0-9]+|[\u0900-\u0963]+", text.lower())) - STOP


def vectors(texts, query=False, title=None):
    if KEY:
        return embed(texts, query=query, title=title)
    # Offline smoke-test mode only. No model is called, and answers are exact extracts.
    result = []
    for text in texts:
        v = [0] * 512
        for token in terms(text) or {"_"}:
            v[int(hashlib.sha256(token.encode()).hexdigest(), 16) % 512] = 1
        result.append(v)
    return result


def split_passage(text, limit=800, overlap=100):
    while len(text) > limit:
        end = text.rfind(". ", limit // 2, limit) + 1
        if not end:
            end = text.rfind(" ", limit // 2, limit)
        if end < 0:
            end = limit
        yield text[:end].strip()
        start = text.find(" ", end - overlap, end)
        text = text[start+1 if start >= 0 else end:].strip()
    if text:
        yield text


def path_for(url):
    u = urlsplit(url)
    if (u.scheme + "://" + u.netloc != SITE or "\\" in url or u.path.startswith("//")
            or u.query or re.search(r"\.(pdf|jpg|png|js|css|zip)$", u.path, re.I)):
        raise ValueError("Use the configured clinic origin and a page or sitemap path without query parameters.")
    return u.path or "/"


def fetch(client, path):
    with client.stream("GET", ORIGIN + path) as r:
        r.raise_for_status()
        data = bytearray()
        for part in r.iter_bytes():
            data.extend(part)
            if len(data) > 1_000_000:
                raise ValueError("Page exceeds 1 MB.")
        return bytes(data)


def discover(start):
    queue = deque([path_for(start)])
    seen = set()
    sitemap = False
    with httpx.Client(timeout=6, trust_env=False) as client:
        while queue:
            path = queue.popleft()
            if path in seen:
                continue
            seen.add(path)
            if len(seen) > 51:
                raise ValueError("Too many URLs for this demo.")
            data = fetch(client, path)
            if path.endswith(".xml") or b"<urlset" in data[:500]:
                sitemap = True
                for loc in ElementTree.fromstring(data).findall(".//{*}loc"):
                    queue.append(path_for(loc.text.strip()))
                continue
            url = SITE + path
            doc = BeautifulSoup(data.decode("utf-8", "replace"), "html.parser")
            if not sitemap:
                for a in doc.select("a[href]"):
                    try:
                        link = path_for(urljoin(url, a["href"]))
                    except ValueError:
                        continue
                    if not link.startswith("/admin") and link not in seen:
                        queue.append(link)
            expired = bool(doc.select_one('meta[name="faq-status"][content="expired"]'))
            for el in doc.select('nav,footer,header,script,style,aside,[class*="cookie" i],[id*="cookie" i],form,noscript'):
                el.decompose()
            main = doc.main or doc.body or doc
            heading = main.h1 or doc.title
            title = heading.get_text(" ", strip=True) if heading else path
            parts = []
            for p in main.select("p,li,dd,tr") + doc.select(".guide article p,article.owner p") or [main]:
                content = p.get_text(" ", strip=True)
                article = p.find_parent("article")
                anchor = ""
                if article and (heading_tag := article.select_one("h2,summary")):
                    content = heading_tag.get_text(" ", strip=True) + ". " + content
                    if re.fullmatch(r"section-\d+", article.get("id", "")):
                        anchor = "#" + article["id"]
                if len(content) >= 10:
                    for passage in split_passage(content):
                        parts.append((passage, p.get("data-hi", "") if len(content) <= 800 else "", anchor))
            if parts:
                yield url, title, expired, parts


def index(db, start):
    db.execute("SELECT pg_advisory_xact_lock(808)")
    count = changed = total = 0
    urls = []
    for url, title, expired, parts in discover(start):
        count += 1
        urls.append(url)
        digest = hashlib.sha256(repr((INDEX_VERSION, title, expired, parts)).encode()).hexdigest()
        row = db.execute("""INSERT INTO pages(url,title,digest,expired) VALUES(%s,%s,%s,%s)
            ON CONFLICT(url) DO UPDATE SET title=excluded.title,digest=excluded.digest,
            expired=excluded.expired,updated=now() WHERE pages.digest<>excluded.digest RETURNING id""",
                         (url, title, digest, expired)).fetchone()
        if not row:
            continue
        changed += 1
        db.execute("DELETE FROM chunks WHERE page=%s", (row["id"],))
        if expired:
            continue
        total += len(parts)
        if total > 300:
            raise ValueError("Too many chunks for one import.")
        embeddings = vectors([t if KEY else title + " " + t + " " + hi for t, hi, _ in parts], title=title)
        with db.cursor() as cur:
            cur.executemany("INSERT INTO chunks(page,body,hi,embedding,anchor) VALUES(%s,%s,%s,%s::vector,%s)",
                            [(row["id"], t, hi, str(v), a) for (t, hi, a), v in zip(parts, embeddings, strict=True)])
    if not count:
        raise ValueError("No readable pages found.")
    db.execute("DELETE FROM pages WHERE NOT (url=ANY(%s))", (urls,))
    db.execute("""INSERT INTO sites VALUES(1,%s,%s,now()) ON CONFLICT(id) DO UPDATE
               SET start=excluded.start,model=excluded.model,checked=now()""", (start, INDEX_VERSION))
    return {"pages": count, "changed": changed}

def retrieve(db, question, history, trace):
    queries = [question]
    if history and KEY:
        queries.append("Previous visitor questions: " + " / ".join(history[-2:]) + "\nCurrent: " + question)
    embeddings = vectors(queries, query=True)
    if len(embeddings) != len(queries):
        raise ValueError("Embedding count mismatch")
    trace.update(queries=queries, dimensions=512, metric="cosine", top_k=TOP_K)
    # Always search the literal query. A second search helps resolve short follow-ups.
    # Keep the strongest cosine score per passage across the two searches.
    candidates = {}
    for i, vector in enumerate(embeddings):
        rows = db.execute("""SELECT title,url || anchor AS url,body,hi,
            1-(embedding <=> %s::vector) AS score
            FROM chunks JOIN pages ON pages.id=chunks.page WHERE NOT expired
            ORDER BY score DESC, url, body LIMIT %s""", (str(vector), TOP_K)).fetchall()
        for row in rows:
            key = (row["url"], row["body"])
            if key not in candidates or row["score"] > candidates[key]["score"]:
                candidates[key] = dict(row, query=i)
    ranked = sorted(candidates.values(), key=lambda r: -r["score"])[:TOP_K]
    trace["passages"] = [
        dict(id=i,title=r["title"],url=r["url"],body=r["body"],score=round(r["score"],6),query=r["query"])
        for i,r in enumerate(ranked)]
    return ranked


def answer(db, question, history=(), trace=None, previous_reply=""):
    trace = {} if trace is None else trace
    trace.update(index=INDEX_VERSION, generator=CHAT if KEY else None, cited=[], state="no index")
    hi = bool(re.search("[\u0900-\u097f]", question))
    trace["intent"] = "offline"
    if KEY:
        titles = db.execute("SELECT DISTINCT title FROM pages WHERE NOT expired ORDER BY title LIMIT 50").fetchall()
        trace["state"] = "classifying"
        route = classify(question,history,[r["title"] for r in titles],previous_reply)
        intent = route["intent"]
        trace.update(intent=intent,language=route["language"],state="direct")
        if intent != "site":
            return route["reply"].strip(), [], intent=="contact"
        hi = route["language"]=="hi"
        if not route["follow_up"]:
            history = ()
        fragment = route["search"].strip()
        trace["search"] = fragment if route.get("mixed") and fragment and fragment in question else question
    fallback = ("मुझे वेबसाइट पर इसकी जानकारी नहीं मिली।" if hi else
                "I couldn’t find that detail on the website.")
    if not db.execute("SELECT 1 FROM sites WHERE model=%s", (INDEX_VERSION,)).fetchone():
        trace["state"]="no index"
        return "The website index isn’t ready. Please try again shortly.", [], False
    trace["state"] = "retrieving"
    search = trace.get("search",question)
    rows = retrieve(db, search, history, trace)
    if KEY and rows:
        trace["state"] = "generating"
        result = explain(search, rows, history, trace=trace)
        if result:
            trace["state"] = "partial" if result[2] else "answered"
            return result
    elif not KEY:
        q = terms(question)
        order = sorted(enumerate(rows),key=lambda item: (
            not q.issubset(terms(item[1]["body"]+" "+item[1]["hi"])),
            "#" in item[1]["url"], -item[1]["score"]))
        for i,row in order:
            if q and q <= terms(row["title"]+" "+row["body"]+" "+row["hi"]):
                trace.update(cited=[i],state="offline extract")
                return (row["hi"] if hi and row["hi"] else row["body"]), [row["url"]], False
    trace["state"] = "abstained"
    return fallback, [], bool(KEY)
