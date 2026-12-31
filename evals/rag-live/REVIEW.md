# Retrieval evaluation

The [51-turn transcript](PEARL-TRANSCRIPT.md) and [stored traces](traces.json) are the complete run after removing clinic-specific answer branches and before the final evidence-review pass. The previous hybrid score is not transferable.

## What was retrieved

The evaluation labels list 58 expected source locations for 39 answerable turns. The labels were written separately from the runtime. They are not passed to the model and are not blind. The [ranking audit](recall.json) found 53 expected locations in the first three results, 58 in the top ten and 52 among the citations. Multiple passages may share an unanchored URL. The other turns include unsupported questions and repetitions. This source-location check does not measure faithfulness of the generated prose.

The live dashboard verified the billing case with 10 retrieved passages and 3 cited. The independent crawl test used a temporary work table, real embeddings and an unrelated site's synthetic HTML. Updating and deleting the price changed the answer without any backend change.

## What was answered

The original automated checks passed 44 of 51 turns. The failures were 2, 4, 5, 18, 33, 34 and 35. The scorer rejected the wording “do not guarantee” on turn 2, even though the stated minimum was right. It required a callback for the booking request. Other errors included an unsupported restriction and four abstentions with the required evidence available. Do not silently count these as correct.

## Rechecks

The files recheck.json, lookup-only-review.json and [reviewed.json](reviewed.json) preserve separate ten-turn trials. They test generation changes, not new retrieval rankings. The latest version reviews proposed calculations and conditional claims against the retrieved passages. It can return source text or abstain when the evidence cannot support a definitive answer. Provider usage and latency can increase. The short reruns do not replace the full run or establish a new 51-turn score.

Before real use, evaluate an independent question set with another site and have staff review ambiguous financial, language and multi-turn cases. Do not treat test answers, staff chats or evaluation files as website content.

The ten targeted reviews corrected the unsupported refund restriction by showing the source text. A mismatched payment and two Hindi balance questions still abstained. In [a later Hindi-only check](hindi.json), the appointment question succeeded, two balances abstained and one turn encountered a service error. The final policy-only fallback for failed calculations passed an isolated simulation. A complete live rerun of this last fallback is outstanding. These files are development evidence, not a deployment approval.
