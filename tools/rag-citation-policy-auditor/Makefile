PYTHON ?= .venv/bin/python
PYTEST ?= .venv/bin/pytest
RUFF ?= .venv/bin/ruff
MYPY ?= .venv/bin/mypy

.PHONY: install lint typecheck test specs bench scale-smoke scale-plan serve docker-build

install:
	python3 -m venv .venv
	$(PYTHON) -m pip install -U pip
	$(PYTHON) -m pip install -e ".[dev,scale,load]"

lint:
	$(RUFF) check src tests scripts auditor.py locustfile.py

typecheck:
	$(MYPY) --strict src/rag_auditor

test:
	$(PYTEST) --cov=src/rag_auditor --cov-branch --cov-fail-under=90 tests

specs:
	$(PYTHON) scripts/export_specs.py

bench:
	$(PYTHON) scripts/run_benchmark.py

scale-smoke:
	$(PYTHON) scripts/build_scale_artifacts.py --profile smoke

scale-plan:
	$(PYTHON) scripts/build_scale_artifacts.py --profile standard --plan-only
	$(PYTHON) scripts/build_scale_artifacts.py --profile enterprise --plan-only

serve:
	$(PYTHON) -m uvicorn rag_auditor.api.server:app --host 0.0.0.0 --port 8003 --reload

docker-build:
	docker build -t rag-citation-policy-auditor:3.0.0 .
