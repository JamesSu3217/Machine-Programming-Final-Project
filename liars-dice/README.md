# Liar’s Dice · Direct answers vs WebPPL

[Four-model report](results/four_models_72/README.md) · [Thinking On chart](results/four_models_72/thinking_on.svg) · [1,152 matched trials](results/four_models_72/matched.csv) · [Shared WebPPL repair metrics](REPAIR_METRICS.md)

## Start here

- [Dataset guide](dataset/README.md) · [Read the 72 questions](dataset/questions.md) · [Answer key](dataset/answers.md)
- [Experiment design](EXPERIMENTS.md) · [Run offline in VS Code](VS_CODE.md)
- [Results by family](results/four_models_72/tiers.csv) · [Paired differences](results/four_models_72/paired.csv)

Run `make check` from this directory to verify the dataset and all published trials. No API calls are required.

## Matched 72-question results

Each row covers the same 72 questions. WebPPL scores show first and final correct counts. Token totals include repairs and count reasoning once within output.

| Model | Thinking | Direct | Original WebPPL (first → final) | Repair calls | Direct tokens | WebPPL tokens |
|---|---|---:|---:|---:|---:|---:|
| [Claude Sonnet 5.5](results/sonnet55_72/comparison.md) | Off | 35 | 67 → 67 | 0 | 150,595 | 133,700 |
| Claude Sonnet 5.5 | On | 69 | 64 → 64 | 0 | 560,791 | 150,819 |
| [GPT-6.1 Terra](results/terra_72/totals.csv) | Off | 11 | 31 → 32 | 3 | 41,868 | 82,875 |
| GPT-6.1 Terra | On | 67 | 71 → 71 | 0 | 211,274 | 102,040 |
| [DeepSeek V4.1 Flash](results/deepseek_72/comparison.md) | Off | 28 | 37 → 47 | 40 | 309,588 | 186,667 |
| DeepSeek V4.1 Flash | On | 71 | 60 → 71 | 11 | 970,402 | 385,132 |
| [GLM-5.2](results/glm_off_72/README.md) | Off | 16 | 18 → 27 | 67 | 294,677 | 229,439 |
| GLM-5.2 | On | 52 | 50 → 56 | 8 | 3,048,938 | 641,299 |

## Interpreting the results

With thinking enabled, Original WebPPL used 52–79% fewer tokens across the four models. Accuracy changes varied by model. GLM answered all 30 T1–T4 questions correctly with Direct. In the other 42 questions, Direct scored 22/42 and WebPPL scored 30/42. Of the 15 Direct responses that reached the output cap without a final answer, WebPPL answered nine correctly.

Use [four_models_72](results/four_models_72/) for the final comparison. The other 72-question directories contain provider diagnostics, including the [Sonnet audit](results/sonnet55_72/repair-audit/README.md), [DeepSeek attempts](results/deepseek_72/attempts.csv) and [GLM WebPPL attempts](results/glm_on_webppl_72/attempts.csv). These overlap with the main table. Do not add their counts together.

Raw responses, credentials and local caches stay outside Git. Rebuilding the final report with `python -m ldice.textbook.four_models` requires those local response archives.
