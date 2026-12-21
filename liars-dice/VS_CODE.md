# Run the benchmark in VS Code

Open the `liars-dice` folder and use its integrated terminal. The commands below use Python 3.11 and Node.js. Skip installation if the environment is already set up.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci
```

| Command | Purpose |
|---|---|
| `make check` | Validate the 72 questions, keys and all 1,152 published scores |
| `make test` | Run unit tests, including local WebPPL execution |
| `make plan` | Preview the full comparison under `runs/textbook/combined72/` |
| `make mock` | Test three matched questions with deterministic answers and one simulated repair |
| `make dataset-check` | Verify all 72 reference programs and both reading copies |

These tasks also appear under **Terminal → Run Task**. They require no API credentials. To preview a subset, run `.venv/bin/python -m ldice.textbook plan --tier T4`. Use `--position F24_S1` to inspect the three T1 policies.

The [published scores](results/four_models_72/matched.csv) are sufficient for offline analysis. Rebuilding provider reports from scratch requires private response archives under `runs/`. Keep credentials in the ignored local `.env` file. Provider scripts that send requests may incur charges.
