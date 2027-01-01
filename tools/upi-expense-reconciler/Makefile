.PHONY: help lint typecheck test cov benchmark scale-smoke scale-standard scale-enterprise export-specs serve docker-build clean

PYTHON ?= python3

help:
	@echo "upi-expense-reconciler targets:"
	@echo "  lint              Run ruff check across src, tests, and scripts"
	@echo "  typecheck         Run mypy --strict on src/upi_reconciler"
	@echo "  test              Run pytest suite"
	@echo "  cov               Run pytest with branch coverage (fail-under 90%)"
	@echo "  benchmark         Run 25k-row throughput and Precision/Recall/F1 benchmark"
	@echo "  scale-smoke       Generate smoke scale artifacts (~60-90 MB) into artifacts/"
	@echo "  scale-standard    Generate standard scale artifacts (~500-850 MB) into artifacts/"
	@echo "  scale-enterprise  Generate enterprise scale artifacts (3M+ rows, ~1.6-2.4 GB)"
	@echo "  export-specs      Regenerate openapi/openapi.json and schemas/*.json"
	@echo "  serve             Launch FastAPI REST server on :8001"
	@echo "  docker-build      Build multi-stage container image"

lint:
	ruff check src tests scripts locustfile.py reconciler.py

typecheck:
	MYPYPATH=src mypy --strict src/upi_reconciler

test:
	PYTHONPATH=src:. pytest -q

cov:
	PYTHONPATH=src:. pytest --cov=src/upi_reconciler --cov-report=term-missing --cov-fail-under=90

benchmark:
	PYTHONPATH=src $(PYTHON) scripts/run_benchmark.py --rows 25000

scale-smoke:
	PYTHONPATH=src $(PYTHON) scripts/build_scale_artifacts.py --profile smoke

scale-standard:
	PYTHONPATH=src $(PYTHON) scripts/build_scale_artifacts.py --profile standard

scale-enterprise:
	PYTHONPATH=src $(PYTHON) scripts/build_scale_artifacts.py --profile enterprise

export-specs:
	PYTHONPATH=src $(PYTHON) scripts/export_specs.py

serve:
	PYTHONPATH=src uvicorn upi_reconciler.api.app:create_app --factory --host 127.0.0.1 --port 8001

docker-build:
	docker build -t upi-expense-reconciler:3.0.0 .

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov build dist *.egg-info
