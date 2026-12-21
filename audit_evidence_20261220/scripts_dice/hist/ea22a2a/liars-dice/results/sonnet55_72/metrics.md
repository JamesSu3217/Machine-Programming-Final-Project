# Claude Sonnet 5.5 · Proposal metrics

Liar’s Dice · 72 questions · 34 positions · 288 archived Anthropic API calls

[Definitions and interpretation](README.md) · [Case data](cases.csv) · [All group metrics](totals.csv) · [Failures](failures.csv)

## All 72 questions

Accuracy uses all questions. TVD and regret use valid predictions. Lower TVD and regret are better.

| Thinking | Method | Valid | First | Final | Accuracy | Mean TVD | Decision | Decision accuracy | Mean regret |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | Direct | 70/72 | 35/72 | 35/72 | 48.6% | 0.06734 | 60/72 | 83.3% | 0.06169 |
| Off | Original WebPPL | 72/72 | 67/72 | 67/72 | 93.1% | 0.01920 | 71/72 | 98.6% | 0.00733 |
| On | Direct | 72/72 | 69/72 | 69/72 | 95.8% | 0.00956 | 71/72 | 98.6% | 0.01946 |
| On | Original WebPPL | 72/72 | 64/72 | 64/72 | 88.9% | 0.02870 | 70/72 | 97.2% | 0.01081 |

## Common questions

These 70 questions have valid predictions in all four conditions. Q64 and Q65 are excluded from all four groups here. [Matched data](matched.csv)

| Thinking | Method | Mean TVD | Decision accuracy | Mean regret |
|---|---|---:|---:|---:|
| Off | Direct | 0.06734 | 85.7% | 0.06169 |
| Off | Original WebPPL | 0.01975 | 98.6% | 0.00754 |
| On | Direct | 0.00983 | 98.6% | 0.02002 |
| On | Original WebPPL | 0.02952 | 97.1% | 0.01112 |

## WebPPL execution and semantic checks

Each program must agree with the reference on the original question and both hidden-dice perturbations within 1e-8. This is an offline behavioral proxy. Direct has no program to test. [Probe data](probes.csv)

| Thinking | Execution success | Both perturbations pass | All three checks pass | Proxy rate | Repairs |
|---|---:|---:|---:|---:|---:|
| Off | 72/72 | 67/72 | 67/72 | 93.1% | 0 |
| On | 72/72 | 64/72 | 64/72 | 88.9% | 0 |

## Tokens and time

Time is in seconds per question. Combined time adds API client latency and local program execution. Thinking tokens are included in output.

| Thinking | Method | Input | Output | Thinking tokens | Total | Mean API | Mean WebPPL | Combined mean | Median | P95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | Direct | 44,154 | 106,441 | 0 | 150,595 | 12.02 | — | 12.02 | 12.35 | 19.27 |
| Off | Original WebPPL | 81,534 | 52,166 | 0 | 133,700 | 5.50 | 2.90 | 8.40 | 7.08 | 16.02 |
| On | Direct | 44,226 | 516,565 | 453,553 | 560,791 | 50.34 | — | 50.34 | 40.33 | 135.62 |
| On | Original WebPPL | 81,606 | 69,213 | 20,919 | 150,819 | 7.11 | 2.18 | 9.28 | 9.47 | 17.68 |

## Error counts

[Case classifications](failures.csv)

| Error | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|
| direct_numeric_miss | 35 | 0 | 3 | 0 |
| implementation_distinct_test | 0 | 0 | 0 | 1 |
| missing_refusal | 2 | 0 | 0 | 0 |
| modeling_bidder_hand | 0 | 5 | 0 | 6 |
| modeling_dice_count | 0 | 0 | 0 | 1 |

## By family

Each cell gives mean TVD / decision accuracy / mean regret. [Breakdown by family, cohort and policy](breakdown.csv)

| Family | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|
| T1 | 0.0000 / 100.0% / 0.0000 | 0.0844 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 | 0.0844 / 100.0% / 0.0000 |
| T2 | 0.0033 / 100.0% / 0.0000 | 0.0753 / 93.3% / 0.0352 | 0.0068 / 100.0% / 0.0000 | 0.0954 / 93.3% / 0.0352 |
| T3 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 |
| T4 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 |
| joint | 0.0720 / 66.7% / 0.1194 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 | 0.0636 / 83.3% / 0.0418 |
| nested | 0.1056 / 75.0% / 0.0336 | 0.0000 / 100.0% / 0.0000 | 0.0461 / 91.7% / 0.1168 | 0.0000 / 100.0% / 0.0000 |
| sensor | 0.1096 / 75.0% / 0.0708 | 0.0000 / 100.0% / 0.0000 | 0.0027 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 |
| dual | 0.1650 / 66.7% / 0.2349 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 | 0.0000 / 100.0% / 0.0000 |
