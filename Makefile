.PHONY: help lint typecheck test measure scale-smoke scale-data verify-vault docker-up docker-down

PYTHON ?= python3
RUFF ?= ruff
MYPY ?= mypy
PYTEST ?= pytest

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
	@echo "  lint          Run ruff check across existing tools/ and suites/"
	@echo "  typecheck     Run mypy --strict on src/ packages in existing services"
	@echo "  test          Run pytest across all existing service test suites"
	@echo "  measure       Run scripts/measure_codebase.py (clean MB & LOC per project)"
	@echo "  scale-smoke   Run scripts/build_scale_artifacts.py --profile smoke in each service"
	@echo "  scale-data    Run scripts/build_scale_artifacts.py --profile standard in each service"
	@echo "  verify-vault  Run tools/verify_vault.py integrity checker"
	@echo "  docker-up     Build and start all configured FastAPI services via docker compose"
	@echo "  docker-down   Stop and remove compose services"

lint:
	@set -e; \
	for d in $(ALL_SERVICE_DIRS); do \
		if [ -d "$$d/src" ]; then \
			echo "==> ruff check $$d"; \
			$(RUFF) check "$$d/src" "$$d/tests"; \
		else \
			echo "==> skip $$d (not yet scaffolded)"; \
		fi; \
	done

typecheck:
	@set -e; \
	for d in $(ALL_SERVICE_DIRS); do \
		if [ -d "$$d/src" ]; then \
			echo "==> mypy --strict $$d/src"; \
			MYPYPATH="$$d/src" $(MYPY) --strict "$$d/src"; \
		else \
			echo "==> skip $$d (not yet scaffolded)"; \
		fi; \
	done

test:
	@set -e; \
	for d in $(ALL_SERVICE_DIRS); do \
		if [ -d "$$d/tests" ]; then \
			echo "==> pytest $$d/tests"; \
			PYTHONPATH="$$d/src:$$d" $(PYTEST) -q "$$d/tests"; \
		else \
			echo "==> skip $$d (not yet scaffolded)"; \
		fi; \
	done

measure:
	$(PYTHON) scripts/measure_codebase.py

scale-smoke:
	@set -e; \
	found=0; \
	for d in $(ALL_SERVICE_DIRS); do \
		if [ -f "$$d/scripts/build_scale_artifacts.py" ]; then \
			echo "==> build scale artifacts (smoke): $$d"; \
			PYTHONPATH="$$d/src" $(PYTHON) "$$d/scripts/build_scale_artifacts.py" --profile smoke; \
			found=1; \
		else \
			echo "==> skip $$d (no scripts/build_scale_artifacts.py yet)"; \
		fi; \
	done; \
	if [ "$$found" -eq 0 ]; then \
		echo "No scale artifact builders present yet (scheduled for Steps 2-8)."; \
	fi

scale-data:
	@set -e; \
	found=0; \
	for d in $(ALL_SERVICE_DIRS); do \
		if [ -f "$$d/scripts/build_scale_artifacts.py" ]; then \
			echo "==> build scale artifacts (standard): $$d"; \
			PYTHONPATH="$$d/src" $(PYTHON) "$$d/scripts/build_scale_artifacts.py" --profile standard; \
			found=1; \
		else \
			echo "==> skip $$d (no scripts/build_scale_artifacts.py yet)"; \
		fi; \
	done; \
	if [ "$$found" -eq 0 ]; then \
		echo "No scale artifact builders present yet (scheduled for Steps 2-8)."; \
	fi

verify-vault:
	$(PYTHON) tools/verify_vault.py

docker-up:
	docker compose --profile tools --profile suites up --build -d

docker-down:
	docker compose --profile tools --profile suites down --remove-orphans
