VENV ?= .venv/bin

.PHONY: lint typecheck test specs sample benchmark scale-smoke serve docker-build

lint:
	$(VENV)/ruff check src tests scripts locustfile.py

typecheck:
	$(VENV)/mypy --strict src/ecom_ops

test:
	$(VENV)/pytest --cov=src/ecom_ops --cov-branch --cov-fail-under=90 tests

specs:
	$(VENV)/python scripts/export_specs.py

sample:
	$(VENV)/python scripts/build_sample_data.py

benchmark:
	$(VENV)/python scripts/run_benchmark.py

scale-smoke:
	$(VENV)/python scripts/build_scale_artifacts.py --profile smoke

serve:
	$(VENV)/uvicorn ecom_ops.api.server:app --host 127.0.0.1 --port 8006 --reload

docker-build:
	docker build -t ecommerce-ops-marketing-analytics:3.0.0 .
