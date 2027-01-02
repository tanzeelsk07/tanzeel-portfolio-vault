# Contributing to `multilingual-ai-eval-annotation`

## Local Development Setup
```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e ".[dev]"
```

## Quality Gates Before Opening a PR
```bash
.venv/bin/ruff check .
.venv/bin/mypy --strict src/ai_eval_suite
.venv/bin/pytest --cov=src/ai_eval_suite --cov-branch --cov-fail-under=90 tests
```

## Conventions
- Strictly typed Python 3.11+ (`from __future__ import annotations`).
- Update `CHANGELOG.md` and `docs/` when changing public schemas or CLI flags.
- Never commit generated datasets inside `artifacts/` or secrets.
