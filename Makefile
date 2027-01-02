.PHONY: help lint typecheck test measure catalog vercel-build scale-smoke scale-data verify-vault docker-up docker-down

PYTHON ?= python3

TOOL_DIRS := \
	tools/upi-expense-reconciler \
	tools/json-schema-self-healer \
	tools/rag-citation-policy-auditor \
	tools/wcag-design-token-studio

SUITE_DIRS := \
	suites/multilingual-ai-eval-annotation \
	suites/ecommerce-ops-marketing-analytics \
	suites/ue5-gamedev-qa-framework

ALL_SERVICE_DIRS := $(TOOL_DIRS) $(SUITE_DIRS)

help:
	@echo "Targets:"
	@echo "  lint          Run ruff check across all 7 services"
	@echo "  typecheck     Run mypy --strict across all 7 src/ packages"
	@echo "  test          Run pytest across all 7 test suites"
	@echo "  measure       Run scripts/measure_codebase.py (clean MB & LOC per project)"
	@echo "  catalog       Regenerate data/projects/catalog.json and repo snapshots"
	@echo "  vercel-build  Build frontend-only dist/ bundle via scripts/build_vercel.mjs"
	@echo "  scale-smoke   Run scripts/build_scale_artifacts.py --profile smoke in each service"
	@echo "  scale-data    Run scripts/build_scale_artifacts.py --profile standard in each service"
	@echo "  verify-vault  Run tools/verify_vault.py full integrity checker"
	@echo "  docker-up     Build and start all 7 FastAPI services via docker compose"
	@echo "  docker-down   Stop and remove compose services"

lint:
	@set -e; \
	for d in $(ALL_SERVICE_DIRS); do \
		echo "==> ruff check $$d"; \
		(cd "$$d" && (test -x .venv/bin/ruff && .venv/bin/ruff check . || ruff check .)); \
	done

typecheck:
	@set -e; \
	for d in $(ALL_SERVICE_DIRS); do \
		echo "==> mypy --strict $$d/src"; \
		(cd "$$d" && (test -x .venv/bin/mypy && .venv/bin/mypy --strict src || mypy --strict src)); \
	done

test:
	@set -e; \
	for d in $(ALL_SERVICE_DIRS); do \
		echo "==> pytest $$d/tests"; \
		(cd "$$d" && (test -x .venv/bin/pytest && .venv/bin/pytest -q tests || PYTHONPATH=src:. pytest -q tests)); \
	done

measure:
	$(PYTHON) scripts/measure_codebase.py --strict

catalog:
	$(PYTHON) scripts/generate_catalog.py

vercel-build:
	node scripts/build_vercel.mjs

scale-smoke:
	@set -e; \
	for d in $(ALL_SERVICE_DIRS); do \
		echo "==> build scale artifacts (smoke): $$d"; \
		(cd "$$d" && (test -x .venv/bin/python && .venv/bin/python scripts/build_scale_artifacts.py --profile smoke || $(PYTHON) scripts/build_scale_artifacts.py --profile smoke)); \
	done

scale-data:
	@set -e; \
	for d in $(ALL_SERVICE_DIRS); do \
		echo "==> build scale artifacts (standard): $$d"; \
		(cd "$$d" && (test -x .venv/bin/python && .venv/bin/python scripts/build_scale_artifacts.py --profile standard || $(PYTHON) scripts/build_scale_artifacts.py --profile standard)); \
	done

verify-vault:
	$(PYTHON) tools/verify_vault.py

docker-up:
	docker compose --profile tools --profile suites up --build -d

docker-down:
	docker compose --profile tools --profile suites down --remove-orphans
