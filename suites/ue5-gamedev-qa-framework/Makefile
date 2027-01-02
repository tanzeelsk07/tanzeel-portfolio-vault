PYTHON ?= .venv/bin/python
RUFF ?= .venv/bin/ruff
MYPY ?= .venv/bin/mypy
PYTEST ?= .venv/bin/pytest

.PHONY: lint typecheck test benchmark scale-smoke specs serve clean

lint:
	$(RUFF) check .

typecheck:
	$(MYPY) --strict src/ue5_qa

test:
	$(PYTEST) --cov=src/ue5_qa --cov-branch --cov-fail-under=90 tests

specs:
	$(PYTHON) scripts/export_specs.py

benchmark:
	$(PYTHON) scripts/run_benchmark.py

scale-smoke:
	$(PYTHON) scripts/build_scale_artifacts.py --profile smoke

serve:
	$(PYTHON) -m ue5_qa.api.server

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage artifacts/scale
