# Sonnet 5.5 · Offline repair audit · 72 questions

Replayed the first cached response for each condition through the current grading and feedback logic. The audit reran the original WebPPL programs with a 60-second limit and rescored Direct responses. Enhanced prompts are outside this comparison. No model calls were made.

| Setting | Method | N | Original correct | Replayed first | Replayed final | Format errors | Pending repairs |
|---|---|---:|---:|---:|---:|---:|---:|
| Off | Direct | 72 | 35 | 35 | 35 | 0 | 0 |
| Off | Original WebPPL | 72 | 67 | 67 | 67 | 0 | 0 |
| On | Direct | 72 | 69 | 69 | 69 | 0 | 0 |
| On | Original WebPPL | 72 | 64 | 64 | 64 | 0 | 0 |

Pending repairs: 0. Completed rows with changed scores: 0. Changed probability values above 1e-9: 0.

The first attempt and at most two repairs share one budget. Only execution and format failures trigger feedback. A wrong probability from a Boolean program is a scored answer. Direct responses remain outside the repair policy.

Direct responses without an answer: Q64 (Off, refusal), Q65 (Off, refusal).

[Case audit](cases.csv) · [Pending cases](pending.json)
