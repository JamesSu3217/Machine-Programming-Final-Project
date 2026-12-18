# Liar’s Dice · Direct answers vs WebPPL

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
