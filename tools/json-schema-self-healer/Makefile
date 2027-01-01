PYTHON ?= .venv/bin/python
PYTEST ?= .venv/bin/pytest
RUFF ?= .venv/bin/ruff
MYPY ?= .venv/bin/mypy

.PHONY: install lint typecheck test bench specs scale-smoke scale-plan serve docker-build

install:
	python3 -m venv .venv
	$(PYTHON) -m pip install -U pip
	$(PYTHON) -m pip install -e ".[dev,load]"

lint:
	$(RUFF) check src tests scripts healer.py locustfile.py

typecheck:
	$(MYPY) --strict src/json_healer

test:
	$(PYTEST) --cov=src/json_healer --cov-branch --cov-fail-under=90 tests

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
	$(PYTHON) -m uvicorn json_healer.api.server:app --host 0.0.0.0 --port 8002 --reload

docker-build:
	docker build -t json-schema-self-healer:3.0.0 .
