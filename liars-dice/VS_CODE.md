# Running the benchmark in VS Code

Open the liars-dice folder in VS Code and choose **Terminal → New Terminal**. The commands below assume macOS or Linux, Python 3.11, Node.js 18, npm and Make. The Microsoft Python extension is optional. The workspace selects the local virtual environment and Make uses it directly.

## First-time setup

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci --ignore-scripts --no-audit --no-fund
```

## Offline checks

| Command | Purpose |
|---|---|
| `make test` | Run local tests, including the V1 reference programs |
| `make check` | Prepare both V1 prompt sets |
| `make v2-check` | Verify the V2 answers and prepare both prompt sets |
| `make v2-reference` | Execute all 48 V2 reference programs locally |
| `.venv/bin/python -m scripts.cross_model` | Recompute the [three-model comparison](results/cross_model/README.md) from portable exports |

These commands require no credentials. The [experimental design](EXPERIMENTS.md) explains the difference between the reference programs and model-generated programs.

## Optional paid inference

Use an authorized Bedrock profile or create a local `.env` from `.env.example` if one does not already exist. Put one complete token after `AWS_BEARER_TOKEN_BEDROCK=` on a single line. Do not paste an export command. Existing shell variables take precedence. The runner reads the ignored local file on each launch. Replace expired credentials only in your local configuration.

Generated programs execute locally. Run them in an isolated environment that prevents generated code from accessing credentials and private files. A subprocess timeout only limits runtime.

| Command | Model responses requested |
|---|---|
| `make smoke` | Two Haiku responses on the first V1 case |
| `make full` | 32 Haiku responses across V1 |
| `.venv/bin/python scripts/smoke_compare.py --v2 --model claude-haiku` | Two responses on V2 Easy 01 |
| `.venv/bin/python scripts/smoke_compare.py --v2 --full --model claude-haiku` | 96 responses across V2 |

For another model, replace `claude-haiku` with `claude-sonnet` or `deepseek.v3.2`. The V1 tasks are also available through **Terminal → Run Task**.

## Reading and resuming a run

Every run creates a fresh directory under `runs/`. Each method has its own `results.jsonl` and `summary.json`. The paired runner writes `comparison.json` after both live methods finish. The WebPPL directory also contains the generated programs. A false `all_requests_returned_responses` indicates missing responses. Check service failures before interpreting the scores.

For an interrupted service response due to throttling, use the latest complete pair of logs containing all selected case IDs. The runner retries only records marked as throttled generation errors. It retains incorrect model answers and writes new files. Substitute your actual run directory for the example paths below.

```bash
make resume RUN=runs/full_TIMESTAMP
.venv/bin/python scripts/smoke_compare.py --v2 --full --model claude-haiku --resume runs/v2_full_TIMESTAMP
```

Use the same model, region, cases and settings as the original run. Do not resume superseded logs. Pacing and service retries can extend the run time.

## Code guide

Follow a case from [V2 inputs](data/v2/cases.jsonl) through [prompt generation](ldice/prompts.py), [the single-method runner](run.py), [the exact oracle](ldice/oracle.py) and [scoring](ldice/scoring.py). The [paired runner](scripts/smoke_compare.py) coordinates the two methods.
