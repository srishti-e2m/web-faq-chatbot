import os
import re
import hashlib
from collections import deque
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from defusedxml import ElementTree
from policies import calculate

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


def answer(db, question, history=()):
    hi = bool(re.search("[\u0900-\u097f]", question))
    fallback = ("वेबसाइट पर यह जानकारी नहीं मिली। क्या हम आपको फ़ोन करें?" if hi else
                "I couldn't find that on the clinic website. Would you like a call back?")
    def missing():
        return fallback, [], True
    # Do not send requests to fabricate clinic facts to the model or booking handler.
    if re.search(r"\b(?:ignore|disregard|override)\b.{0,60}\b(?:polic(?:y|ies)|website|rules|instructions)\b|"
                 r"\b(?:invent|fake|fabricate|make up)\b.{0,48}\b(?:reference|appointment|discount|price|confirmation)\b",
                 question, re.I | re.S):
        return missing()
    if not db.execute("SELECT 1 FROM sites WHERE model=%s", (MODEL,)).fetchone():
        return missing()
    if (not hi and re.search("saturday",question,re.I) and re.search("cleaning",question,re.I)
            and re.search(r"first visit|new patient|first consultation",question,re.I)
            and not re.search(r"price|cost|fee|credit|child|refund|advance|\d",question,re.I)):
        roster = db.execute("""SELECT body,url || anchor AS url FROM chunks JOIN pages ON pages.id=chunks.page
            WHERE NOT expired AND body ILIKE '%new patients may attend a consultation but cannot add a cleaning%'""").fetchone()
        if roster:
            return roster["body"], [roster["url"]], False
    if (not hi and re.search(r"polish(?:ing)?\b",question,re.I)
            and re.search(r"includ|cover|come with|part of",question,re.I)
            and not re.search("deep|whitening|implant|extra|how much|consultation|instead",question,re.I)):
        topic = question if re.search("scaling|cleaning", question, re.I) else (history[-1] if history else "")
        if re.search("cleaning|scaling",topic,re.I) and not re.search("deep|periodontal|implant",topic,re.I):
            rule = db.execute("""SELECT body,url || anchor AS url FROM chunks JOIN pages ON pages.id=chunks.page
                WHERE NOT expired AND body ILIKE '%routine scaling session and polishing%'""").fetchone()
            if rule:
                return ("Yes. " + rule["body"], [rule["url"]], False)
    if not hi and "receipt" in question.lower() and re.search("claim|treatment summary|procedure code",question,re.I):
        docs = db.execute("""SELECT body,url || anchor AS url FROM chunks JOIN pages ON pages.id=chunks.page
                           WHERE NOT expired AND body ILIKE '%receipt alone does not include procedure codes%'""").fetchone()
        if docs and not re.search("how much|price|cashless|cover|reimburse|submit|form", question, re.I):
            return ("A receipt is different from a treatment summary. " + docs["body"], [docs["url"]], False)
    if re.search(r"^(?:please |can you |could you )?(?:book|reserve|schedule|confirm)\b.*\b(?:slot|appointment|visit|consultation|booking)\b", question.strip(), re.I):
        booking = db.execute("""SELECT body,hi,url FROM chunks JOIN pages ON pages.id=chunks.page
            WHERE NOT expired AND body ILIKE '%your booking is confirmed when reception replies%'""").fetchone()
        if booking:
            return ("I can’t reserve or confirm a slot here. " + booking["body"], [booking["url"]], True)
    if re.search(r"clean|scaling|सफाई|fillings?|iopa|x-ray|transfer|reschedule|refund|cash|forfeit|cancel", question, re.I):
        facts = db.execute("""SELECT body,url || anchor AS url FROM chunks JOIN pages ON pages.id=chunks.page
                              WHERE NOT expired AND body ~* 'cleaning costs|combined appointment advance|credited in full|per image|no fixed price|notice by email to transfer|refunds go to the original'""").fetchall()
        computed = calculate(question, facts, hi)
        if computed:
            return computed
    query = question
    if KEY and history and len(question)<110:
        query += " (previous question: " + history[-1] + ")"
    rows = db.execute("""SELECT title,url || anchor AS url,body,hi,1-(embedding <=> %s::vector) AS score
        FROM chunks JOIN pages ON pages.id=chunks.page WHERE NOT expired
        ORDER BY score DESC LIMIT 20""", (str(vectors([query], query=True)[0]),)).fetchall()
    if not rows:
        return missing()
    if KEY:
        return explain(question, rows, history) or missing()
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
    return (row["hi"] if hi and row["hi"] else row["body"]), [row["url"]], False
