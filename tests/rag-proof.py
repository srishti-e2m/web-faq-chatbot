"""Run inside the API container. Temp tables shadow all production index tables."""
from unittest.mock import patch
from time import sleep
import secrets

from app import connect
import indexer
import gemini

assert gemini.KEY, "Live Gemini required"
url = indexer.SITE + "/"
name = "Juniper " + secrets.token_hex(3)
question = f"What is the cost of a weekend pottery workshop at {name}?"
first = 600 + secrets.randbelow(300)
second = first + 137
with connect() as db:
    for table in ("sites","pages","chunks"):
        db.execute(f"CREATE TEMP TABLE {table} (LIKE public.{table} INCLUDING INDEXES INCLUDING DEFAULTS)")
    db.execute("CREATE TEMP SEQUENCE scratch_ids")
    db.execute("ALTER TABLE pages ALTER COLUMN id SET DEFAULT nextval('scratch_ids')")
    for expected in (first, second, None):
        fact = f"<p>A weekend pottery workshop costs ₹{expected} per visitor.</p>" if expected else ""
        html = f"<main><h1>{name}</h1><p>Visitors may store bicycles by the side gate.</p>{fact}</main>"
        with patch.object(indexer,"fetch",return_value=html.encode()):
            assert indexer.index(db,url)["changed"]==1
            assert indexer.index(db,url)["changed"]==0
        trace={}
        with patch.object(gemini,"call",wraps=gemini.call) as calls:
            result,links,callback=indexer.answer(db,question,trace=trace)
        print(expected, result,links,trace["state"],flush=True)
        methods=[call.args[1] for call in calls.call_args_list]
        assert methods[:3]==["generateContent","batchEmbedContents","generateContent"]
        assert trace["sent_ids"]==list(range(len(trace["passages"])))
        if expected:
            assert str(expected) in result and not callback and links==[url]
            assert str(expected) in trace["passages"][0]["body"]
        else:
            assert callback and not links and str(first) not in result and str(second) not in result
        sleep(4)
    db.rollback()
print("Live change and removal checks passed")

