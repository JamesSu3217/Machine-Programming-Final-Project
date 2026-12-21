# Liar’s Dice · Direct answers vs WebPPL

[Four-model report](results/four_models_72/README.md) · [Thinking On chart](results/four_models_72/thinking_on.svg) · [1,152 matched trials](results/four_models_72/matched.csv) · [Shared WebPPL repair metrics](REPAIR_METRICS.md)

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

See the [Sonnet repair audit](results/sonnet55_72/repair-audit/README.md), [DeepSeek analysis](results/deepseek_72/findings.md) and [DeepSeek attempt log](results/deepseek_72/attempts.csv). DeepSeek returned the model alias `deepseek-flash`. The [Sonnet prompt ablation](results/sonnet55_72/ablation24/comparison.md) reuses the first 24 questions and adds Enhanced WebPPL only for that subset.

Run `python3 scripts/verify_results72.py` from this directory to check the Sonnet and DeepSeek CSVs against the answer keys with the Python standard library. The full report builders require local API records under `runs/`. Raw responses, private caches and credentials are excluded from the repository.

## GLM-5.2 · Complete results

The [12-question pilot](results/glm_pilot/totals.csv) is included once in each full condition. The [Thinking Off comparison](results/glm_off_72/README.md) and [Thinking On WebPPL comparison](results/glm_on_webppl_72/README.md) include execution and repair logs. The [T1–T4 analysis](results/glm_on_t14/README.md) covers 30 questions. Its budget estimates predate the final runs.

With Thinking On, GLM in the Direct condition answered all 30 T1–T4 questions correctly and 22 of 42 advanced questions correctly. Fifteen Direct responses reached the output limit without a final answer. WebPPL answered nine of those 15 questions correctly. See the [Direct results by batch](results/four_models_72/glm_direct_batches.csv) and the [four-model tier breakdown](results/four_models_72/tiers.csv).

Run `python -m ldice.textbook.four_models` from this directory to rebuild the comparison offline with the local archives. The [paired results](results/four_models_72/paired.csv) use 10,000 bootstrap draws over 34 positions. Costs use the original billing currency.

## Benchmark resources

[Sonnet 5.5 proposal metrics](results/sonnet55_72/metrics.md) · [Scoring definitions and failure audit](results/sonnet55_72/README.md)

[72-question benchmark and 12-question screen](data/extension48/README.md) · [Question booklet](data/extension48/questions72.md)

[Final 24-question bank](data/final24/README.md) · [Questions](data/final24/questions.md) · [Answer key](data/final24/key.md)

[Joint inference test set](data/joint/README.md) · [T3 and T4 candidate bank](data/advanced/README.md) · [V3 candidate questions and validation](data/v3/README.md) · [Team protocol and offline commands](ldice/textbook/README.md) · Run `make textbook-plan` to preview one matched position. The original pilot commands below retain their original settings.

How well does a model update its belief after observing a bid? Each task gives the observer's dice, a fixed claim and an explicit bidding policy. The model either returns a probability or writes a WebPPL program that computes it. A Python oracle calculates the exact posterior independently.

## Start with the experimental design

[Experimental design and worked example](EXPERIMENTS.md) · [V2 case table](data/v2/overview.md) · [Run history](RUN_HISTORY.md) · [VS Code guide](VS_CODE.md)

The observer holds [2, 5] and hears the claim “at least one 1” with three hidden dice. The answer changes from 42.13% to 70.82% to 77.48% as the bidder switches from random bidding to a truth-dependent policy to a policy based on private dice. The observer should challenge the first bid and accept the other two.

V2 compares three models on the same 48 cases using Direct and WebPPL, for 288 responses. Eight positions recur under all three policies, providing a controlled comparison of how the bidder’s behavior changes the posterior. The remaining 24 cases expand coverage. The earlier 16-case V1 pilot is reported separately.

## V2 results

| Model | Direct probability | WebPPL probability | Direct action | WebPPL action |
|---|---:|---:|---:|---:|
| [Claude Haiku 4.5](results/haiku/v2/results.md) | 0/48 | 46/48 | 24/48 | 47/48 |
| [Claude Sonnet 4.6](results/sonnet/v2/results.md) | 16/48 | 48/48 | 48/48 | 48/48 |
| [DeepSeek V3.2](results/deepseek/v2/results.md) | 0/48 | 31/48 | 19/48 | 43/48 |

These counts use post hoc unified extraction and an absolute tolerance of 0.000001. Sonnet’s 48 Direct responses failed the original format check. All 48 recovered values were within 0.001 of the oracle. Each model produced one answer per method and case. The comparison includes the extra modeling guidance and execution engine supplied to WebPPL.

[Error analysis and figure captions](results/cross_model/README.md) · [Report figures](results/cross_model/figures.pdf) · [Unified scores](results/cross_model/scores.jsonl) · [Historical prototype](PROTOTYPE.md)

## Inspect existing results offline

From the repository root, run the following with Python 3.11. No API key or WebPPL installation is required for these comparisons.

```bash
cd liars-dice
python3 -m scripts.cross_model
python3 compare.py results/haiku/v1/direct.jsonl results/haiku/v1/webppl.jsonl
python3 compare.py results/haiku/v2/direct.jsonl results/haiku/v2/webppl.jsonl
```

The JSONL exports retain task definitions, model settings, oracle answers, predictions, scores, token counts and generation latency. Raw responses, request histories and local paths stay out of the exports. The comparison script aggregates stored scores.

## Run local checks

From this directory with Python 3.11 and Node.js 18 available:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci --ignore-scripts --no-audit --no-fund
make test
make v2-check
make v2-reference
```

[Team integration](INTEGRATION.md) · [V2 design](data/v2/README.md) · [48 cases with answers](data/v2/overview.md) · [VS Code setup](VS_CODE.md)

## Optional paid runs

Configure Bedrock locally using the ignored `.env` file or an AWS profile. The runner executes generated WebPPL locally. Use an isolated environment without sensitive files or credentials accessible to generated programs. A timeout alone provides no isolation.

- `make smoke` runs a single V1 case with both methods.
- `make full` runs V1 (32 model responses).
- `.venv/bin/python scripts/smoke_compare.py --v2 --full` runs V2 (96 model responses).

Fresh logs go under the ignored `runs/` directory. The original `make audit` requires the local December V1 raw logs. Use the two offline comparisons above on a fresh clone.
