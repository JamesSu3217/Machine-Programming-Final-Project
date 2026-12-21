# Liar’s Dice · 72 matched questions

Each model answered the same 72 questions under each of four conditions. Each row includes any repairs. Token counts use each provider’s tokenizer. Reasoning tokens are already included in output. Costs exclude local execution, taxes and credits.

| Model | Thinking | Method | First | Final | Accuracy | Input | Output | Mean tokens | USD |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| GPT-6.1 Terra | Off | Direct | 11 | 11 | 15.3% | 28,948 | 12,920 | 582 | 0.0935 |
| GPT-6.1 Terra | Off | Original WebPPL | 31 | 32 | 44.4% | 55,827 | 27,048 | 1,151 | 0.1914 |
| GPT-6.1 Terra | On | Direct | 67 | 67 | 93.1% | 28,948 | 182,326 | 2,934 | 0.9406 |
| GPT-6.1 Terra | On | Original WebPPL | 71 | 71 | 98.6% | 52,720 | 49,320 | 1,417 | 0.2993 |
| Claude Sonnet 5.5 | Off | Direct | 35 | 35 | 48.6% | 44,154 | 106,441 | 2,092 | 1.1527 |
| Claude Sonnet 5.5 | Off | Original WebPPL | 67 | 67 | 93.1% | 81,534 | 52,166 | 1,857 | 0.6847 |
| Claude Sonnet 5.5 | On | Direct | 69 | 69 | 95.8% | 44,226 | 516,565 | 7,789 | 5.2541 |
| Claude Sonnet 5.5 | On | Original WebPPL | 64 | 64 | 88.9% | 81,606 | 69,213 | 2,095 | 0.8553 |
| DeepSeek V4.1 Flash | Off | Direct | 28 | 28 | 38.9% | 29,211 | 280,377 | 4,300 | 0.1721 |
| DeepSeek V4.1 Flash | Off | Original WebPPL | 37 | 47 | 65.3% | 122,555 | 64,112 | 2,593 | 0.0474 |
| DeepSeek V4.1 Flash | On | Direct | 71 | 71 | 98.6% | 31,011 | 939,391 | 13,478 | 0.5678 |
| DeepSeek V4.1 Flash | On | Original WebPPL | 60 | 71 | 98.6% | 69,926 | 315,206 | 5,349 | 0.1980 |

## Paired changes from Direct to Original WebPPL

The 95% percentile intervals use 10,000 bootstrap draws over 34 positions. All questions sharing a position stay together. Changes use final answers. These intervals describe variation across positions, not repeated model calls.

| Model | Thinking | Accuracy change (pp) | 95% interval | WebPPL only correct | Direct only correct | Token change | Cost change |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-6.1 Terra | Off | +29.2 | [+13.4, +44.3] | 28 | 7 | +97.9% | +104.6% |
| GPT-6.1 Terra | On | +5.6 | [+0.0, +12.3] | 5 | 1 | -51.7% | -68.2% |
| Claude Sonnet 5.5 | Off | +44.4 | [+24.1, +66.7] | 36 | 4 | -11.2% | -40.6% |
| Claude Sonnet 5.5 | On | -6.9 | [-15.4, +1.5] | 3 | 8 | -73.1% | -83.7% |
| DeepSeek V4.1 Flash | Off | +26.4 | [+8.1, +47.0] | 28 | 9 | -39.7% | -72.5% |
| DeepSeek V4.1 Flash | On | +0.0 | [-4.2, +3.7] | 1 | 1 | -60.3% | -65.1% |

## Protocol and pricing

The probability tolerance is max(0.0005, 0.02 × reference probability). Only WebPPL execution or format errors qualify for up to two repairs. A valid but incorrect probability ends the attempt. No enhanced prompt is included. Thinking follows each provider’s existing benchmark configuration. Terra uses none for Off and the model default for On. Its 48 pilot results and one matching smoke result are included once.

Estimated USD per million tokens, in uncached input / cached input / output order.

- [OpenAI](https://developers.openai.com/api/docs/pricing) $1 / $0.05 / $5. Default cache writes cost $1.25 per million tokens.
- [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) $2 / $0.10 / $10.
- [DeepSeek](https://api-docs.deepseek.com/quick_start/pricing) $0.15 / $0.003 / $0.60. The API reported deepseek-flash. All recorded calls were on the weekend in UTC.

Rebuild offline from the liars-dice directory with ` .venv/bin/python -m ldice.textbook.compare72`. This requires the local response archives. The matched CSV contains all 864 scored observations.
