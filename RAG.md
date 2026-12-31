# How Pearl answers a question

## See a real retrieval

Open the local staff dashboard, select **Chats**, choose a recent question and expand **Inspect retrieval**. Older messages from before tracing was introduced have no inspection panel. The numbers displayed beside each excerpt are cosine similarities to a search input. They are not probabilities and do not measure answer accuracy.

For the first turn in [the recorded run](evals/rag-live/traces.json), the visitor asked for the total and remaining balance for a same-day appointment after an advance.

| Rank | Similarity | Passage | Used in reply |
| --- | ---: | --- | --- |
| 1 | 0.766896 | Treatment prices | Yes |
| 2 | 0.760197 | Advance reconciliation | Yes |
| 3 | 0.740155 | Consultation adjustment | Yes |
| 4 | 0.716539 | Reservation policy | No |

The first result supplies the fees. The second explains whether the advance is deducted. The third explains when the consultation fee is credited. The retrieved material determines which rules are available. Changing the site requires a successful recrawl.

## From HTML to an answer

1. The crawler follows the configured site or sitemap, removes repeated page furniture, and splits content into passages of up to 800 characters. Long passages use sentence or word boundaries and up to 100 characters of overlap. Store the source URL and section anchor. Exclude explicitly archived pages.
2. For each changed page, format each document as `title: {actual page title} | text: {passage}`. Request 512 values per passage from Gemini Embedding 2 and store them in a pgvector column. The page digest includes an index format version to invalidate stale vectors. Embedding and index updates use a database transaction.
3. Format each question as `task: question answering | query: {visitor text}`. Use the same embedding model and dimension. For follow-ups also embed a separate contextual search with the last two questions. The unmodified question always gets its own search.
4. Rank with `1 - (embedding <=> query_vector)`. The pgvector operator returns cosine distance. Smaller distance means higher similarity. The system uses exact search, appropriate for this small index. Fetch ten candidates per search, deduplicate identical source passages, take their best score and retain ten overall. No minimum score is assumed to prove relevance.
5. Supply Gemini with the current question, up to three prior visitor questions, and the ranked IDs, titles and passage text. No answer key, lead details or test files are read by the backend. History can contain visitor-entered personal details. Treat it as context only. The system prompt contains general instructions about scope, evidence, language and output format.
6. Gemini reviews supported drafts against the same passages, including whether a proposed calculation applies. This adds latency and consumes provider quota. When unsupported exclusivity is detected, show the relevant excerpts with a callback offer. Parse the structured draft, reject invalid passage IDs and build links from the database. Gemini identifies any missing portion. For computed amounts Gemini identifies the applicable items, quantities and supporting passage IDs. Python checks the numbers and sums them. This cannot prove that the model selected all the right items.
7. Persist the ranked passages and citation selections with this turn. The staff-only endpoint returns the trace on demand. The visitor only receives the answer, links and callback option. Old traces retain previous website text after a recrawl. Restrict access and define retention before handling real visitors.

The no-key mode uses hashed tokens and extractive answers for local smoke tests. It does not call Gemini. Only the Gemini path demonstrates semantic RAG.

## Check that the index controls answers

The live test substitutes synthetic HTML at the download boundary. It uses a random unrelated business name and prices, real embeddings, temporary PostgreSQL tables, pgvector search and real Gemini generation. It also checks that an unchanged import skips indexing. The temporary data rolls back. No public clinic content is modified.

```powershell
Get-Content tests/rag-proof.py -Raw | docker compose exec -T api python -
```

An early live trial returned ₹753, then ₹890, then no source and a callback after removal. This checks dependence on current content for one scenario, not immunity to hallucinations or privacy leakage.

## Evaluate retrieval and generation separately

The following uses provider quota and writes synthetic test chats. Use the local demo with the default admin code, API on port 8000 and website on 8080. The staff trace script also accepts ADMIN_TOKEN in the local shell environment. Do not commit keys.

```powershell
node tests/replay-rag.mjs
Set-Location evals/rag-live
node ../../tests/retrieval-metrics.mjs
node ../../tests/check-citations.mjs
node ../../tests/score-pearl.mjs
node ../../tests/pearl-report.mjs
Set-Location ../..
```

The evaluation-only source labels check whether required URLs or anchored sections were retrieved. A page without an anchor can have multiple paragraphs at that URL. A hit is not proof that every relevant sentence was retrieved. The answer checks look for expected facts, languages and callbacks. They can flag valid paraphrases or miss unsupported claims. Inspect the transcript for semantic accuracy. These are development questions, not a blind test.

References: [Google embedding input formats](https://ai.google.dev/gemini-api/docs/embeddings) and [pgvector cosine distance](https://github.com/pgvector/pgvector#querying).

For Hindi, vector search uses the original question. After retrieval the drafting step requests an English rendering of the question and checks its numbers. The answer is requested in Hindi. This costs an additional provider call. An invalid monetary draft can trigger a retry and then a qualitative policy response with a callback. [Read the evaluation and limitations](evals/rag-live/REVIEW.md).
