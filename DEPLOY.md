# Publish from PowerShell

Run from the project folder. The GitHub remote and main branch already exist. If needed install the CLIs first, then reopen PowerShell.

```powershell
winget install --id GitHub.cli -e
npm.cmd install -g @railway/cli vercel
```

## GitHub

```powershell
gh auth login
gh auth setup-git
git push -u origin feat/pearl-experience
gh pr create --base main --head feat/pearl-experience --title "Redesign Pearl Dental with interactive treatments and visit planning" --body "Adds treatment explorer, owner profile, visit planner, linked policy sections and browser checks. See DEMO.md."
gh pr checks --watch
```

Review the PR and run these separately when ready.

```powershell
gh pr merge feat/pearl-experience --merge
git switch main
git pull --ff-only origin main
```

## Hosting

1. In Railway create a project with a PostgreSQL template that includes **pgvector** and persistent storage. Add an empty service named **api** and generate a public domain for it. Use port 8000 and set PORT=8000. The backend runs CREATE EXTENSION IF NOT EXISTS vector on startup.
2. Deploy the static site with the public API origin. Enter the full HTTPS URL without a trailing slash. Run Vercel in frontend and choose the current directory as root. The first build establishes the production domain. The second sets canonical sitemap links. Use the stable production alias without deployment protection.

```powershell
vercel login
$api = Read-Host 'Railway API origin including https'
Set-Location frontend
vercel deploy --prod --build-env "API_URL=$api"
$site = Read-Host 'Stable Vercel production origin including https'
vercel deploy --prod --build-env "API_URL=$api" --build-env "SITE_URL=$site"
Set-Location ..
```

Save API_URL and SITE_URL as Production environment variables in Vercel too for future builds. Never put GEMINI_API_KEY or ADMIN_TOKEN in Vercel.

3. In Railway api Variables, set DATABASE_URL with the reference picker to the database service's private DATABASE_URL. Set SITE_URL and CRAWL_ORIGIN both to the exact Vercel origin. Set ADMIN_TOKEN to a long random private value. Add GEMINI_API_KEY for embeddings and answers. Set GEMINI_MODEL to gemini-3.1-flash-lite. Optionally set RECRAWL_HOURS=24. Use the Railway dashboard for secrets so values stay out of shell history.
4. From the repository root, deploy only the backend folder. Select the project and production environment when linking. Leave the Railway service root directory unset.

```powershell
railway login
railway link
railway up ./backend --path-as-root --service api --detach
# Wait for the Railway deployment to become active first.
Invoke-RestMethod "$api/health"
Start-Process "$site/admin/"
Start-Process "$site/"
```

Expect ten pages. If the API started before the site was public, import the homepage in the dashboard. Repeat DEMO.md on the deployed domains. Check that every citation opens the public site. Record the verified URLs in README.md.

CLI references [Railway](https://docs.railway.com/cli/deploying) and [Vercel](https://vercel.com/docs/cli/deploy).
