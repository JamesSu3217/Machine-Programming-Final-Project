# Liar’s Dice · Thinking On · Original WebPPL

All four models use the same 72 questions and the original prompt. Only GLM Batch 3 required new API calls. The 12 GLM pilot questions are included once. Each row includes all repair calls.

| Model | First | Final | Final accuracy | Tokens | Mean tokens | Reasoning tokens | Estimated cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| GLM-5.2 | 50/72 | 56/72 | 77.8% | 641,299 | 8,906.9 | 526,981 | CNY 16.5701 |
| GPT-6.1 Terra | 71/72 | 71/72 | 98.6% | 102,040 | 1,417.2 | 21,027 | USD 0.2993 |
| Claude Sonnet 5.5 | 64/72 | 64/72 | 88.9% | 150,819 | 2,094.7 | 20,919 | USD 0.8553 |
| DeepSeek V4.1 Flash | 60/72 | 71/72 | 98.6% | 385,132 | 5,349.1 | 273,073 | USD 0.1980 |

## Execution and repair

| Model | First valid | Repaired trials | Repair calls | Recovered | Repair tokens |
|---|---:|---:|---:|---:|---:|
| GLM-5.2 | 64/72 | 8 | 8 | 6 | 64,039 |
| GPT-6.1 Terra | 72/72 | 0 | 0 | 0 | 0 |
| Claude Sonnet 5.5 | 72/72 | 0 | 0 | 0 | 0 |
| DeepSeek V4.1 Flash | 61/72 | 11 | 11 | 11 | 40,674 |

The target probability must be within 2% relative error or 0.0005 absolute error, whichever tolerance is larger. Execution and format errors qualify for at most two repairs. A valid but inaccurate probability ends the trial. See the [shared metrics](../../REPAIR_METRICS.md).

## GLM cost breakdown

- pilot · 10/12 correct · 108,784 tokens · CNY 2.8659
- batch3 · 46/60 correct · 532,515 tokens · CNY 13.7042

[BigModel rates](https://docs.bigmodel.cn/cn/guide/start/pricing) in CNY per million tokens are 8 for uncached input, 2 for cached input and 28 for output. Reasoning is included in output. Other models use the [archived USD estimates](../terra_72/README.md). Tokenizers differ across providers. No currency conversion or local execution cost is included.

[GLM attempts](attempts.csv) · [GLM scores](cases.csv) · [All matched questions](matched.csv) · [Results by tier](tiers.csv) · [Summary](comparison.csv)
