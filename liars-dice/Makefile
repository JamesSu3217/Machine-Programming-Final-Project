PYTHON ?= .venv/bin/python
.PHONY: help check test plan mock dataset-check combined72-plan
help:
	@echo "make check          Verify 72 cases and 1,152 scored trials"
	@echo "make test           Run local tests"
	@echo "make plan           Preview all model requests offline"
	@echo "make mock           Simulate one matched position offline"
	@echo "make dataset-check  Verify 72 reference models with WebPPL"

check:
	$(PYTHON) scripts/verify_results72.py

test:
	$(PYTHON) -m unittest discover -s tests -v

plan combined72-plan:
	$(PYTHON) -m ldice.textbook plan

mock:
	$(PYTHON) -m ldice.textbook mock --position F24_S1

dataset-check:
	$(PYTHON) scripts/build_dataset.py
