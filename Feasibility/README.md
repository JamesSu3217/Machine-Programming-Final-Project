# Game benchmark feasibility study

Start with [feasibility_report.md](feasibility_report.md). The report recommends a bounded poker pilot, documents data hazards, and separates the Mahjong probability probes from a full strategic Mahjong benchmark.

## Reproduce the study

Python 3.11 or later is sufficient for the audit and exact reference calculations; they use only the standard library. From this directory:

```powershell
python audit.py
python pilot.py
python verify_webppl.py
```

The last step requires Node on PATH and WebPPL 0.9.15 installed under `runtime/node_modules/webppl`. That installation is already present locally. To recreate it on another machine with npm:

```powershell
npm install --prefix runtime --save-exact webppl@0.9.15
```

If `python` is not configured on this Windows machine, the Python executable used for this study is:

```text
C:\Users\89238\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe
```

The first audit of 10,088 small PHH files can take longer than subsequent runs because of filesystem caching. None of these scripts downloads Tenhou records or calls an LLM API.

## Outputs

- `results/dataset_audit.json`: measured local dataset inventory, input validity, duplicate checks and leakage findings.
- `results/pilot_tasks.json`: nine task definitions, provenance, assumptions and exact answers. For local development; do not send this whole file to a model.
- `results/model_inputs.jsonl`: model-facing questions without aggregate gold answers. Shared helper tables deliberately supply poker showdown outcomes and Mahjong wait sets.
- `results/pilot_results.json`: exact Python results, calculation timings and execution status.
- `results/webppl_verification.json`: WebPPL outputs, numeric discrepancies and per-program timings.
- `webppl/*.wppl`: hand-authored/generated reference programs; these are not model-generated outputs.

Running `pilot.py` regenerates the tasks and resets their WebPPL status; run `verify_webppl.py` afterward. The validator independently executes each reference program and checks against the Python fractions at absolute tolerance `1e-10`.

The local `.gitignore` excludes runtime dependencies and outputs containing Tenhou-derived positions or local answers. It is not a license determination. Consult Tenhou's source restrictions before distributing data or derived examples.
