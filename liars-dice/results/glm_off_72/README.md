# Liar’s Dice · Thinking Off · 72 matched questions

Each model answered each question once per method. Original WebPPL permits up to two repairs for execution or format errors. Valid numerical mistakes receive no feedback. First and final counts include all 72 trials.

| Model | Method | First | Final | Accuracy | Mean tokens | Estimated API cost |
|---|---|---:|---:|---:|---:|---:|
| GLM-5.2 | Direct | 16 | 16 | 22.2% | 4,092.7 | CNY 7.6478 |
| GLM-5.2 | Original WebPPL | 18 | 27 | 37.5% | 3,186.7 | CNY 3.0013 |
| GPT-6.1 Terra | Direct | 11 | 11 | 15.3% | 581.5 | USD 0.0935 |
| GPT-6.1 Terra | Original WebPPL | 31 | 32 | 44.4% | 1,151.0 | USD 0.1914 |
| Claude Sonnet 5.5 | Direct | 35 | 35 | 48.6% | 2,091.6 | USD 1.1527 |
| Claude Sonnet 5.5 | Original WebPPL | 67 | 67 | 93.1% | 1,856.9 | USD 0.6847 |
| DeepSeek V4.1 Flash | Direct | 28 | 28 | 38.9% | 4,299.8 | USD 0.1721 |
| DeepSeek V4.1 Flash | Original WebPPL | 37 | 47 | 65.3% | 2,592.6 | USD 0.0474 |

## Paired changes from Direct to final WebPPL

| Model | Change (pp) | 95% interval | WebPPL only correct | Direct only correct | Token change | Cost change |
|---|---:|---:|---:|---:|---:|---:|
| GLM-5.2 | +15.3 | [+0.0, +30.0] | 19 | 8 | -22.1% | -60.8% |
| GPT-6.1 Terra | +29.2 | [+13.4, +44.3] | 28 | 7 | +97.9% | +104.6% |
| Claude Sonnet 5.5 | +44.4 | [+24.1, +66.7] | 36 | 4 | -11.2% | -40.6% |
| DeepSeek V4.1 Flash | +26.4 | [+8.1, +47.0] | 28 | 9 | -39.7% | -72.5% |

Intervals use 10,000 paired bootstrap samples of the 34 positions. Each sampled position retains all its questions. Intervals do not describe repeated generations.

GLM includes 24 pilot trials and one Direct smoke trial. [New batches](batches.csv) exclude those earlier trials. [Attempt records](attempts.csv) include repairs. [GLM case scores](cases.csv) and [all four models](matched.csv) use the [shared repair metrics](../../REPAIR_METRICS.md).

Estimated GLM charges use [BigModel rates](https://docs.bigmodel.cn/cn/guide/start/pricing) of CNY 8 per million uncached input tokens, 2 for cached input and 28 for output. The other models use [archived USD estimates](../terra_72/README.md). Compare percentage changes within models. Tokenizers vary across providers. No currency conversion, credits or local execution costs are included.
