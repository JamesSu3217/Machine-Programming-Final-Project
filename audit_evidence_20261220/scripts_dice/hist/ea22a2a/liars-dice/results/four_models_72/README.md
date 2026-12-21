# Liar’s Dice · Four models on 72 matched questions

Each model answered each question once under each of four conditions. The 1,152 scored trials include all failed programs and missing answers. Extra repair calls count toward usage, not the question count.

![Thinking On results](thinking_on.svg)

## Thinking On

| Model | Method | First | Final | Accuracy | Mean tokens | Total tokens | Estimated cost |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-6.1 Terra | Direct | 67/72 | 67/72 | 93.1% | 2,934 | 211,274 | USD 0.9406 |
| GPT-6.1 Terra | Original WebPPL | 71/72 | 71/72 | 98.6% | 1,417 | 102,040 | USD 0.2993 |
| Claude Sonnet 5.5 | Direct | 69/72 | 69/72 | 95.8% | 7,789 | 560,791 | USD 5.2541 |
| Claude Sonnet 5.5 | Original WebPPL | 64/72 | 64/72 | 88.9% | 2,095 | 150,819 | USD 0.8553 |
| DeepSeek V4.1 Flash | Direct | 71/72 | 71/72 | 98.6% | 13,478 | 970,402 | USD 0.5678 |
| DeepSeek V4.1 Flash | Original WebPPL | 60/72 | 71/72 | 98.6% | 5,349 | 385,132 | USD 0.1980 |
| GLM-5.2 | Direct | 52/72 | 52/72 | 72.2% | 42,346 | 3,048,938 | CNY 84.7585 |
| GLM-5.2 | Original WebPPL | 50/72 | 56/72 | 77.8% | 8,907 | 641,299 | CNY 16.5701 |

| WebPPL minus Direct | Accuracy change (pp) | 95% interval | Token change | Cost change |
|---|---:|---:|---:|---:|
| GPT-6.1 Terra | +5.6 | [+0.0, +12.3] | -51.7% | -68.2% |
| Claude Sonnet 5.5 | -6.9 | [-15.4, +1.5] | -73.1% | -83.7% |
| DeepSeek V4.1 Flash | +0.0 | [-4.2, +3.7] | -60.3% | -65.1% |
| GLM-5.2 | +5.6 | [-6.6, +19.4] | -79.0% | -80.5% |

## Thinking Off

| Model | Method | First | Final | Accuracy | Mean tokens | Total tokens | Estimated cost |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-6.1 Terra | Direct | 11/72 | 11/72 | 15.3% | 582 | 41,868 | USD 0.0935 |
| GPT-6.1 Terra | Original WebPPL | 31/72 | 32/72 | 44.4% | 1,151 | 82,875 | USD 0.1914 |
| Claude Sonnet 5.5 | Direct | 35/72 | 35/72 | 48.6% | 2,092 | 150,595 | USD 1.1527 |
| Claude Sonnet 5.5 | Original WebPPL | 67/72 | 67/72 | 93.1% | 1,857 | 133,700 | USD 0.6847 |
| DeepSeek V4.1 Flash | Direct | 28/72 | 28/72 | 38.9% | 4,300 | 309,588 | USD 0.1721 |
| DeepSeek V4.1 Flash | Original WebPPL | 37/72 | 47/72 | 65.3% | 2,593 | 186,667 | USD 0.0474 |
| GLM-5.2 | Direct | 16/72 | 16/72 | 22.2% | 4,093 | 294,677 | CNY 7.6478 |
| GLM-5.2 | Original WebPPL | 18/72 | 27/72 | 37.5% | 3,187 | 229,439 | CNY 3.0013 |

| WebPPL minus Direct | Accuracy change (pp) | 95% interval | Token change | Cost change |
|---|---:|---:|---:|---:|
| GPT-6.1 Terra | +29.2 | [+13.4, +44.3] | +97.9% | +104.6% |
| Claude Sonnet 5.5 | +44.4 | [+24.1, +66.7] | -11.2% | -40.6% |
| DeepSeek V4.1 Flash | +26.4 | [+8.1, +47.0] | -39.7% | -72.5% |
| GLM-5.2 | +15.3 | [+0.0, +30.0] | -22.1% | -60.8% |

## GLM-5.2 · Thinking On Direct

| Source | Questions | Correct | Truncated | Tokens | CNY |
|---|---:|---:|---:|---:|---:|
| pilot | 12 | 9 | 2 | 461,233 | 12.8136 |
| batch4 | 12 | 12 | 0 | 174,603 | 4.8187 |
| batch5 | 12 | 12 | 0 | 351,003 | 9.7524 |
| batch6 | 6 | 2 | 1 | 310,933 | 8.6520 |
| batch7 | 10 | 7 | 2 | 545,008 | 15.1643 |
| batch8 | 10 | 4 | 6 | 609,831 | 16.9681 |
| batch9 | 10 | 6 | 4 | 596,327 | 16.5893 |

## Reading the results

The answer tolerance is max(0.0005, 2% of the reference probability). Direct gets one generation. Original WebPPL allows up to two repairs after execution or format errors. The final score includes repairs. See the [shared definitions](../../REPAIR_METRICS.md).

Paired intervals use 10,000 bootstrap draws over 34 positions, retaining all related questions. They describe variation across game positions, not repeated calls. Tokenizers and thinking implementations vary by provider. Reasoning tokens are included in output.

Estimated charges use recorded tokens and cache hits. [BigModel](https://docs.bigmodel.cn/cn/guide/start/pricing) charges CNY 8, 2 and 28 per million uncached input, cached input and output tokens respectively. Other models use the [archived USD rates](../terra_72/README.md). No currency conversion, taxes, credits or local execution costs are included.

[All trials](matched.csv) · [Summary](comparison.csv) · [Paired differences](paired.csv) · [Tier breakdown](tiers.csv) · [GLM Direct cases](glm_direct_on.csv) · [GLM Direct batches](glm_direct_batches.csv)
