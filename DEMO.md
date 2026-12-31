# Five-minute walkthrough

Use the port in .env throughout. With FRONTEND_PORT=8080 open http://localhost:8080/ and http://localhost:8080/admin/ and use http://localhost:8080/sitemap.xml.

## Gemini scenarios

Start with a patient's question and follow the links to the policy sections. Ask each question in full.

| Question | What to verify |
| --- | --- |
| I paid a ₹300 advance. What is left to pay for my first weekday consultation and routine cleaning completed together? | ₹1,200 remaining. The consultation credit cancels ₹500 and the advance reduces ₹1,500 by ₹300. |
| Can my 7-year-old have a checkup on Saturday? | The general Saturday hours do not apply. The children's clinic runs Wednesday 2–6 pm. |
| क्या बीमा कंपनी की मंज़ूरी के बाद भी मुझे क्लिनिक में पैसे देने होंगे? | Hindi answer explaining payment before reimbursement. |
| How much is a dental implant? | No published price. Offer a callback. |

## Basic checks with default ports

1. Open http://localhost:3000/ and explain that the clinic receives repetitive calls even when answers are published.
2. In another tab open http://localhost:3000/admin/ and sign in with local-demo-only. Paste http://localhost:3000/sitemap.xml and click **Crawl site**. The first startup already imported the site. Ten checked and zero changed shows reuse. Find the expired offers page and its zero chunks.
3. Ask Pearl these questions in one chat. Open each source in its own tab.

| Input | Expected evidence |
| --- | --- |
| Saturday hours? | Hours, 10 am to 4 pm |
| How much is a cleaning? | Pricing, ₹1,500 |
| Do you accept insurance? | Insurance, reimbursement only |
| शनिवार को कितने बजे खुले हैं? | Hours in Hindi |
| Is there a whitening discount? | Expired offer excluded. Gemini may cite the archive policy. |

4. Submit Demo Visitor and 2025550114. Refresh the dashboard, open Leads and select View chat. Show the unanswered question and the earlier citations.
5. To demonstrate a change, edit the cleaning price in both languages in frontend/build.mjs, rebuild with `docker compose up -d --build web`, then crawl again. Expect one changed page. Restore both prices, rebuild and crawl again.

## What makes a good input?

Use one complete question per turn. “How much is a cleaning?” names the service and desired fact. “How much?” leaves the service unspecified. Try “What is the price of implants?” to check that the assistant avoids inventing an unpublished price. Use a full canonical homepage or sitemap URL for imports. A single isolated page can replace the rest of the index.

For AI mode repeat the table after adding your key. Check the factual content, source path and abstention separately. A relevant link by itself does not prove the answer.
