# Reading the Sonnet 5.5 results

[Interactive comparison](dashboard.html) · [Full tables](comparison.md) · [Case scores](cases.csv) · [Matched pairs](pairs.csv)

## Accuracy and token use

Direct with adaptive thinking earned the highest score (69/72). Original WebPPL with thinking off answered two fewer questions correctly and used 76.2% fewer tokens (133,700 vs 560,791). The aggregate rank hides a reversal across question families. Direct led on T1–T4 in both settings. WebPPL led on the new advanced families in both settings. Token counts exclude local computation and do not measure wall time or dollar cost.

## Difficulty and generalization beyond the pilot

The remaining 36 cases include six T2 questions and 30 new advanced questions. The advanced block across the whole bank contains those 30 plus six from the pilot. In the 30 advanced cases outside the pilot, Direct scored 4/30 with thinking off and 28/30 with thinking on. Original WebPPL scored 30/30 in both settings. The pilot pattern persisted, though Direct did solve some advanced cases without thinking.

Sensor produced the lowest Off Direct score (0/12) and the largest On Direct mean usage (18,374 tokens). In the 36 advanced cases, On Direct used 448,266 tokens for 34 correct answers, while On WebPPL used 89,926 for 36 correct answers. In T3 and T4 all four conditions reached the ceiling. This data supports distinguishing the advanced block from T1–T4, with limited resolution among the advanced families under adaptive thinking.

Only one of the 18 advanced pairs passed both numerical checks with Off Direct. It predicted the correct direction in 14 pairs. Both WebPPL settings passed both questions in every pair. This separates directional sensitivity from accurate probability estimation.

## Error checks

The API stopped two Off Direct Dual answers (Q64 and Q65) with a refusal code. These count as unanswered. Direct still scored only 1/10 on the remaining Dual cases in that setting. No call reached its output cap. All WebPPL programs ran without repair.

Five of five Off WebPPL misses and six of eight On WebPPL misses involved private-hand bids. The programs used the observer's known count for the bidder’s emission likelihood. This makes the likelihood constant across the bidder’s hidden hands. The other two On misses involved Q25 (distinct-face test) and Q21 (incorrect number of hidden dice). An offline check replacing the Q25 array callback with a distinct-count test recovered the reference value. No diagnostic edit changed a score.

## Scope

The benchmark deliberately screens for evidence-sensitive positions. Its 72 cases represent 34 position IDs, each sampled once per condition. Use position-level grouping in any uncertainty analysis. The settings have different output limits, and the aggregate is sensitive to how heavily the advanced families are weighted.
