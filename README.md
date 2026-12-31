# Pearl Dental | Website FAQ chatbot

Project 08 · Retrieval augmented generation

Visitors ask about clinic logistics, open the cited page or request a callback. Staff manage website imports and review conversations and leads.

## Start locally

With Docker Desktop running, open PowerShell in this folder.

```powershell
docker compose up -d --build
Invoke-RestMethod http://localhost:8000/health
```

Allow a moment for database startup. Open the [clinic](http://localhost:3000/), [staff dashboard](http://localhost:3000/admin/) or [FastAPI docs](http://localhost:8000/docs). The local code is `local-demo-only`. Links assume the default FRONTEND_PORT=3000. For FRONTEND_PORT=8080 open http://localhost:8080/ and http://localhost:8080/admin/ instead. Use localhost in your browser so the origin matches. Ten fictional pages seed on first startup. Chats and leads appear through interaction. Stop with `docker compose down`. The database volume persists.

## Enable AI

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
docker compose up -d --build
docker compose logs --tail 20 api
```

Set GEMINI_API_KEY in .env before recreating the API. The dashboard should show gemini-embedding-2. Changing modes triggers reindexing. If startup import fails, retry Crawl site. Gemini mode uses 512-dimensional embeddings and gemini-3.1-flash-lite for plain-language answers across multiple sources. Without a key, hash-v2 provides deterministic keyword retrieval. Set RECRAWL_HOURS=24 to enable daily checks.

## Embed

Replace both origins with your deployed services. For a separate host, add its exact origin to EXTRA_ORIGINS on the API. Separate multiple origins with commas without spaces.

```html
<script defer src="https://clinic.example/widget.js" data-api="https://api.example"></script>
```

The widget uses Shadow DOM for style isolation. The launcher opens it on demand. Each new page load starts a new chat. Citations open in another tab.

## Test

Use the default key-free .env.example settings, Node 22+ and Google Chrome. Tests add fictional chats and leads and refresh the demo index.

```powershell
node tests/smoke.mjs
npm.cmd install --no-save --no-package-lock playwright@1.56.1
node tests/browser.mjs
```

See [demo and sample inputs](DEMO.md), [design and limitations](DECISIONS.md) and [GitHub, Railway and Vercel commands](DEPLOY.md). No live deployment yet.

## Retrieval and evaluation

From the staff dashboard, open Chats and expand **Inspect retrieval** under a new answer. See [RAG.md](RAG.md) for the implementation, model inputs, live tests, scoring and limitations. The [previous report](PEARL-EVALUATION.md) describes the retired hybrid approach only. The current live results are under [evals/rag-live](evals/rag-live).

The API sends the question, recent conversation questions and retrieved website excerpts to Gemini. The admin-only retrieval record persists in PostgreSQL. Use fictional visitor data.
