# Sonnet 5.5 · Repair policy audit

**No additional calls are required.** All 288 original scores and 995,905 tokens reconcile with the [72-question report](../comparison.md). [Case-level audit](cases.csv)

The audit rebuilt the request for each of 72 questions under four conditions and matched 288 unique Anthropic response IDs to the raw cache. It rescored 144 Direct responses and reran 144 Original WebPPL programs offline with WebPPL 0.9.15 and a 60-second limit per execution. The separate Enhanced ablation is outside this audit. No historical scores were overwritten. No new API calls were made.

| Thinking | Method | First | Final | Missing repairs |
|---|---|---:|---:|---:|
| Off | Direct | 35/72 | 35/72 | 0 |
| Off | Original WebPPL | 67/72 | 67/72 | 0 |
| On | Direct | 69/72 | 69/72 | 0 |
| On | Original WebPPL | 64/72 | 64/72 | 0 |

All WebPPL programs ran and produced Boolean distributions. The updated rule allows up to two total repairs for execution errors or invalid return formats, including format_mismatch. No eligible failures occurred. The 13 wrong_distribution cases had valid return types and failed numerical scoring. They remain incorrect without repair.

- Off missed questions 3, 6, 27, 30 and 33.
- On missed questions 3, 6, 21, 25, 27, 30, 33 and 36.
- Direct Off questions 64 and 65 ended with refusal. Both remain missing and count as failures under the Direct protocol.

The first and final flags matched the single saved attempt for every case. All available numeric predictions were unchanged. All eight tests in tests/test_textbook.py passed, including format feedback, mixed support and the shared retry limit.
