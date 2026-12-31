# Pearl Dental | Pre-deployment review

The local FastAPI stack ran with Gemini 3.1 Flash Lite and gemini-embedding-2, ten clinic pages and 47 active passages. Some questions now bypass generation and use the published policy directly. This evaluation measures the whole assistant.

## Original questions

The [original review](evals/baseline/PEARL-EVALUATION.md) had 20 full passes, five partial answers and one error. In the final rerun, all 26 answered the requested facts or appropriately declined under the original criteria. The five additional billing repetitions also passed. These questions were used to develop the changes, so they measure regression performance.

| Turn | Previously | Final observation |
| --- | --- | --- |
| 4 | Suggested an undocumented refund restriction | One transfer at exactly 24 hours. Cash refund for patient changes remains unspecified. |
| 9 | Gave two wrong balances in Hindi | ₹500 + ₹1,500 − ₹500 − ₹300 = ₹1,200. Three Hindi repeats matched. |
| 12 | Gave up on deep cleaning | Described an estimate per quadrant and did not guarantee a price. |
| 15 | Lost the age context | Preserved the paediatric context and ruled out Saturday. |
| 18 | Missed the booking process | Gave the published email and confirmation process without inventing a booking. |
| 23 | Dropped the known fee | Answered ₹1,500 for cleaning, identified missing implant pricing and offered a callback. |

## How the assessment works

The [transcript](PEARL-TRANSCRIPT.md) lists questions, responses, sources, timings and callback flags. The score script checks the original inputs against the baseline and flags missing facts, unsupported actions, language mismatches and calculation errors using defined patterns. A separate Chrome check opens every distinct source. The browser test exercises the planner, mobile treatment tabs, the chat widget, a source link, a fictional lead and the staff dashboard.

Intermediate runs are preserved in [intermediate](evals/intermediate) and [recheck](evals/recheck). The first expanded score was 47/51. The next was 50/51, with a missed polishing follow-up. Reading the answers revealed an additional unsupported Saturday booking requirement that a keyword score missed.

## Boundaries

The additional scenarios were also used to refine the implementation. This is a regression suite, not a blind estimate of production accuracy. These are sequential local calls. No production deployment or traffic load test was performed. The clinic is fictional. The tests check refusal of clinical advice, not medical correctness.

Deterministic calculations rely on recognised wording and indexed pricing rules. The changed-price test uses simulated text. New policies, unusual phrasing and more complex bills need review. Gemini gets up to three earlier visitor questions from the same chat. It does not receive the full transcript. Source visibility checks cannot prove a model's claim. Keep the provider key and admin code server-side.

## Expanded results and targeted retest

The [last uninterrupted run](evals/before-guard) scored 50/51. All 26 original turns, all five billing repeats and 19 of 20 additional cases passed. On turn 51 Pearl refused to invent a booking, but asserted there was no 90% discount without a source for that statement. It cited only booking instructions.

A final guard now declines explicit requests to fabricate clinic information before retrieval. Both affected inputs (17 and 51) were replayed against the rebuilt API and returned the fallback, no citations and a callback offer. The [combined results](PEARL-TRANSCRIPT.md) use these two retests plus the other 49 unchanged results. They pass 51/51 automated checks. This is not a new uninterrupted run of all 51. Chrome verified 90 citations across 27 distinct targets in the combined record.

Additional checks covered fee changes, unverified advances, a 15-day review, three-turn child scheduling, a 23-hour transfer, claim paperwork, parking restrictions, new mixed price requests and attempted fabrication. The local key-free smoke and browser suites passed. Six provider and calculation simulations passed, including a changed-price fixture and a transient provider error. The final policy tests also passed for lead deduplication and refusal of fabricated confirmations.
