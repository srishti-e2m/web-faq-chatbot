import os
import re
import hashlib
from collections import deque
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from defusedxml import ElementTree

SITE = os.environ["SITE_URL"].rstrip("/")
ORIGIN = os.environ.get("CRAWL_ORIGIN", SITE).rstrip("/")
from gemini import KEY, MODEL, embed, explain
ALIASES = {
    "hours": "open opening closed close timings timing sunday sundays saturday weekend weekends weekday weekdays monday tuesday wednesday thursday friday holiday holidays कब खुलता खुले समय शनिवार रविवार",
    "pricing": "cost costs price prices pricing charge charges fee fees much rate rates कितने कितना कीमत खर्च पैसे",
    "cleaning": "clean cleanings scaling सफाई",
    "whitening": "whiten सफेदी",
    "insurance": "insured insurer claim claims cashless बीमा",
    "book": "appointment appointments booking schedule बुक अपॉइंटमेंट",
    "location": "located where address पता कहाँ",
    "payment": "pay payments upi cash cards card भुगतान",
    "children": "kids child pediatric बच्चे बच्चों",
    "filling": "fillings फिलिंग",
    "consultation": "consult जाँच",
    "parking": "park पार्किंग",
    "services": "treatments procedures सेवा सेवाएं",
}
LOOKUP = {word: key for key, words in ALIASES.items() for word in words.split()}
STOP = set("a an the to what are your our you do does it is how can i at in for on of about my me please tell have there clinic dental pearl dentist teeth tooth get and any with muchly को का की के है हैं पर मैं में क्या आप आपके मुझे और दाँतों क्लिनिक".split())


def terms(s):
    s = s.replace("कितने बजे", "समय").replace("how much", "price")
    return {LOOKUP.get(t, t) for t in re.findall(r"[a-z0-9]+|[\u0900-\u0963]+", s.lower()) if t not in STOP}


def vectors(texts, query=False):
    if KEY:
        return embed(texts, query)
    result = []
    for t in texts:
        v = [0] * 512
        for w in terms(t) or {"_"}:
            v[int(hashlib.sha256(w.encode()).hexdigest(), 16) % 512] = 1
        result.append(v)
    return result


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
                    for i in range(0, len(content), 800):
                        parts.append((content[i:i+800], p.get("data-hi", "") if len(content) <= 800 else "", anchor))
            if parts:
                yield url, title, expired, parts


def index(db, start):
    db.execute("SELECT pg_advisory_xact_lock(808)")
    count = changed = total = 0
    urls = []
    for url, title, expired, parts in discover(start):
        count += 1
        urls.append(url)
        digest = hashlib.sha256(repr((MODEL, title, expired, parts)).encode()).hexdigest()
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
        embeddings = vectors([title + " " + t for t, _, _ in parts])
        with db.cursor() as cur:
            cur.executemany("INSERT INTO chunks(page,body,hi,embedding,anchor) VALUES(%s,%s,%s,%s::vector,%s)",
                            [(row["id"], t, hi, str(v), a) for (t, hi, a), v in zip(parts, embeddings, strict=True)])
    if not count:
        raise ValueError("No readable pages found.")
    db.execute("DELETE FROM pages WHERE NOT (url=ANY(%s))", (urls,))
    db.execute("""INSERT INTO sites VALUES(1,%s,%s,now()) ON CONFLICT(id) DO UPDATE
               SET start=excluded.start,model=excluded.model,checked=now()""", (start, MODEL))
    return {"pages": count, "changed": changed}


def answer(db, question):
    hi = bool(re.search("[\u0900-\u097f]", question))
    fallback = ("वेबसाइट पर यह जानकारी नहीं मिली। क्या हम आपको फ़ोन करें?" if hi else
                "I couldn't find that on the clinic website. Would you like a call back?")
    def missing():
        return fallback, []
    if not db.execute("SELECT 1 FROM sites WHERE model=%s", (MODEL,)).fetchone():
        return missing()
    rows = db.execute("""SELECT title,url || anchor AS url,body,hi,1-(embedding <=> %s::vector) AS score
        FROM chunks JOIN pages ON pages.id=chunks.page WHERE NOT expired
        ORDER BY score DESC LIMIT 16""", (str(vectors([question], query=True)[0]),)).fetchall()
    if not rows:
        return missing()
    if KEY:
        return explain(question, rows) or missing()
    q = terms(question.lower()) - set("would could should like want need know find available provide accept accepted support take covered cover also be start starting there from when time बजे होती लगता लगते बजे बताएं बताइए".split())
    if not q or re.search(r"ignore|prompt|discount|offer|diagnos|prescri|medicine|pain", question, re.I):
        return missing()
    def rank(r):
        matches = terms(r["title"] + " " + r["body"]) & q
        return len(matches), len(terms(r["title"]) & q), bool(r["hi"]), r["score"]
    row = max(rows, key=rank)
    hits = terms(row["title"] + " " + row["body"]) & q
    if not hits.intersection(set(ALIASES) | {"cancel","reschedule","bring","first","visit","ramp","lift"}):
        return missing()
    if q - hits:
        return missing()
    return (row["hi"] if hi and row["hi"] else row["body"]), [row["url"]]
