.PHONY: v2-build v2-check v2-reference help audit check test smoke full resume
PYTHON := .venv/bin/python

help:
	@echo 'make v2-build       Rebuild V2 cases and answer key'
	@echo 'make v2-check       Verify V2 and prepare both prompt sets offline'
	@echo 'make v2-reference   Execute 48 local WebPPL reference programs'
	@echo 'make audit           Check saved December pilot results offline'
	@echo 'make check           Prepare 16 prompts per method; no model requests'
	@echo 'make test            Run local tests; no model requests'
	@echo 'make smoke           Run one matched case (2 model tasks)'
	@echo 'make full            Run full comparison (32 model tasks)'
	@echo 'make resume RUN=...  Retry only throttled tasks from a previous run'

check:
	$(PYTHON) scripts/smoke_compare.py --full --dry-run

test:
	$(PYTHON) -m unittest discover -s tests -v

smoke:
	$(PYTHON) scripts/smoke_compare.py

full:
	$(PYTHON) scripts/smoke_compare.py --full

resume:
	@test -n "$(RUN)" || (echo 'Set RUN to a previous run directory, e.g. runs/full_20261216T125152.070797Z'; exit 1)
	$(PYTHON) scripts/smoke_compare.py --full --resume "$(RUN)"

audit:
	$(PYTHON) -m scripts.audit_baseline

v2-build:
	$(PYTHON) -m scripts.build_v2

v2-check:
	$(PYTHON) -m unittest discover -s tests -p test_v2.py -v
	$(PYTHON) scripts/smoke_compare.py --v2 --full --dry-run

v2-reference:
	$(PYTHON) run.py --cases data/v2/cases.jsonl --mode reference --timeout 90
