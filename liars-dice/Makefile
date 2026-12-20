.PHONY: v2-build v2-check v2-reference help audit check test smoke full resume
PYTHON := .venv/bin/python

help:
	@echo 'make final24-check     Verify the 24-question bank offline'
	@echo 'make final24-plan      Preview the standard 24-question experiment'
	@echo 'make joint-check       Verify 12 joint inference cases offline'
	@echo 'make joint-plan        Preview the joint inference prompts offline'
	@echo 'make advanced-check    Verify T3 and T4 with Python and WebPPL'
	@echo 'make advanced-plan     Preview the five T3 and T4 pilot questions'
	@echo 'make v3-check          Verify 12 candidate questions offline'
	@echo 'make v3-plan           Preview six pilot cases offline'
	@echo 'make textbook-plan     Preview three matched cases offline'
	@echo 'make textbook-mock     Test Direct and repair without API calls'
	@echo 'make textbook-rescore  Regrade saved V2 predictions offline'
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

.PHONY: textbook-plan textbook-mock textbook-rescore
textbook-plan:
	$(PYTHON) -m ldice.textbook plan --position shared_02

textbook-mock:
	$(PYTHON) -m ldice.textbook mock --position shared_02

textbook-rescore:
	$(PYTHON) -m ldice.textbook rescore

.PHONY: v3-plan v3-check
v3-plan:
	$(PYTHON) -m ldice.textbook plan --bank v3-pilot

v3-check:
	$(PYTHON) -m unittest discover -s tests -p test_challenge.py -v

.PHONY: advanced-build advanced-check advanced-plan
advanced-build:
	$(PYTHON) scripts/build_advanced.py

advanced-check:
	$(PYTHON) scripts/build_advanced.py --check

advanced-plan:
	$(PYTHON) -m ldice.textbook plan --bank advanced-pilot

.PHONY: joint-check joint-plan
joint-check:
	$(PYTHON) scripts/check_joint.py

joint-plan:
	$(PYTHON) -m ldice.textbook plan --bank joint

.PHONY: final24-check final24-plan
final24-check:
	$(PYTHON) scripts/build_final24.py

final24-plan:
	$(PYTHON) -m ldice.textbook plan --bank final24

.PHONY: extension48-check extension48-plan combined72-plan
extension48-check:
	$(PYTHON) scripts/build_extension48.py

extension48-plan:
	$(PYTHON) -m ldice.textbook plan --bank extension48

combined72-plan:
	$(PYTHON) -m ldice.textbook plan --bank combined72

.PHONY: sonnet55-metrics
sonnet55-metrics:
	$(PYTHON) scripts/probe_sonnet55.py
	$(PYTHON) scripts/proposal_metrics.py
