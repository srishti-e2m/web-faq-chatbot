# Pearl Dental | Website FAQ chatbot

Project 08 · Retrieval augmented generation

Visitors ask about clinic logistics, open the cited page or request a callback. Staff manage website imports and review conversations and leads.

## Start locally

With Docker Desktop running, open PowerShell in this folder.

```powershell
docker compose up -d --build
Invoke-RestMethod http://localhost:8000/health
```

Allow a moment for database startup. Open the [clinic](http://localhost:3000/), [staff dashboard](http://localhost:3000/admin/) or [FastAPI docs](http://localhost:8000/docs). The local code is `local-demo-only`. Use localhost in your browser so the origin matches. Ten fictional pages seed on first startup. Chats and leads appear through interaction. Stop with `docker compose down`. The database volume persists.

## Enable AI

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
docker compose up -d --force-recreate api
docker compose logs --tail 20 api
```

Set OPENAI_API_KEY in .env before recreating the API. The dashboard should show text-embedding-3-small. Changing modes triggers reindexing. If startup import fails, retry Crawl site. OpenAI mode uses 512-dimensional embeddings and gpt-4o-mini for grounded passage selection. Without a key, hash-v1 provides deterministic keyword retrieval. Set RECRAWL_HOURS=24 to enable daily checks.

## Embed

Replace both origins with your deployed services. For a separate host, add its exact origin to EXTRA_ORIGINS on the API. Separate multiple origins with commas without spaces.

```html
<script defer src="https://clinic.example/widget.js" data-api="https://api.example"></script>
```

The widget uses Shadow DOM for style isolation. The demo homepage opens it on wide screens. Each new page load starts a new chat. Citations open in another tab.

## Test

Use the default local settings, Node 22+ and Google Chrome. Tests add fictional chats and leads and refresh the demo index.

```powershell
node tests/smoke.mjs
npm.cmd install --no-save --no-package-lock playwright@1.56.1
node tests/browser.mjs
```

See [demo and sample inputs](DEMO.md), [design and limitations](DECISIONS.md) and [GitHub, Railway and Vercel commands](DEPLOY.md). No live deployment yet.
