PYTHON ?= python3
VENV ?= .venv/bin

.PHONY: lint typecheck test specs sample benchmark scale-smoke serve docker-build

lint:
	$(VENV)/ruff check src tests scripts locustfile.py wcag_audit.py

typecheck:
	$(VENV)/mypy --strict src/token_studio

test:
	$(VENV)/pytest --cov=src/token_studio --cov-branch --cov-fail-under=90 tests

specs:
	$(VENV)/python scripts/export_specs.py

sample:
	$(VENV)/python scripts/build_sample_data.py

benchmark:
	$(VENV)/python scripts/run_benchmark.py

scale-smoke:
	$(VENV)/python scripts/build_scale_artifacts.py --profile smoke

serve:
	$(VENV)/uvicorn token_studio.api.server:app --host 127.0.0.1 --port 8004 --reload

docker-build:
	docker build -t wcag-design-token-studio:3.0.0 .
