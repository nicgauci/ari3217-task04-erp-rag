# CI: lint, knowledge validation (Entry 3), tests, data validation and the gate, in that order.
PYTHON ?= .venv/bin/python
export PYTHONPATH := src

.PHONY: ci lint kg test validate gate data holdout track drift compare

ci:
	$(MAKE) lint
	$(MAKE) kg
	$(MAKE) test
	$(MAKE) validate
	$(MAKE) gate

lint:
	$(PYTHON) -m ruff check src scripts tests

test:
	$(PYTHON) -m pytest -q

validate:
	$(PYTHON) -m erp_rag.validate

gate:
	$(PYTHON) -m erp_rag.gate

kg:
	$(PYTHON) -m erp_rag.knowledge

# Download (Kaggle, Apache-2.0) and extract the PDFs once; not part of the gate.
data:
	$(PYTHON) -c "import yaml; from pathlib import Path; from erp_rag import extract; s = yaml.safe_load(open('config/config.yaml')); extract.configure(Path('data'), s['kaggle_handle']); print(len(extract.extract_all()), 'documents')"

# One-off and tracking targets (not run in CI).
holdout:
	$(PYTHON) scripts/freeze_holdout.py

track:
	$(PYTHON) scripts/track_runs.py

drift:
	$(PYTHON) scripts/drift_report.py

compare:
	$(PYTHON) scripts/compare_knowledge.py
