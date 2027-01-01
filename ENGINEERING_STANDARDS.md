# Engineering Standards — `tanzeel-portfolio-vault` (Python-First Enterprise Edition)

Every flagship tool in `tools/` (4) and every consolidated suite in `suites/` (3) **must** conform to the checklist below before merging into `main`.

---

## 1. Runtime & Package Layout
- **Python version:** `>=3.11` (tested in CI on **3.11** and **3.12**).
- **Mandatory `src/` layout** (no top-level module shadowing):
  ```text
  <tools|suites>/<service-name>/
  ├── pyproject.toml           # PEP 621 metadata, entrypoints, [tool.ruff], [tool.mypy], [tool.pytest]
  ├── Dockerfile               # Multi-stage python:3.12-slim, non-root user, exposes assigned port
  ├── locustfile.py            # Locust load test suite targeting core API routes
  ├── scripts/
  │   └── build_scale_artifacts.py  # Generates gitignored 50–350 MB realistic datasets into artifacts/
  ├── data/                    # Tiny committed sample fixtures only (< 1 MB)
  ├── artifacts/               # Gitignored scale outputs (*.db, *.parquet, *.jsonl, reports)
  ├── src/<pkg_name>/
  │   ├── __init__.py
  │   ├── py.typed             # PEP 561 typed package marker
  │   ├── api.py               # FastAPI app (/health, /metrics, versioned /v1/* routes)
  │   ├── cli.py               # Console script entrypoint
  │   ├── logging_config.py    # Structured JSON logger with request/correlation IDs
  │   ├── schemas.py           # Pydantic v2 request/response/domain models
  │   └── ...                  # Focused domain modules (rules, engine, store, reporters)
  └── tests/
      ├── conftest.py
      ├── test_*.py            # Unit + API integration tests (pytest + httpx/TestClient)
      └── test_properties.py   # Hypothesis property-based invariant tests
  ```
- **Single Source of Truth (Strict):** **NO duplicated root Python scripts** alongside `src/` (e.g., no root `healer.py`, `auditor.py`, `reconciler.py`, `wcag_audit.py` duplicating `src/<pkg>/`). All CLI entrypoints, tests, and API routers import exclusively from `<pkg_name>`.

---

## 2. API & Data Contract Standards (FastAPI + Pydantic v2)
- Use **FastAPI** with **Pydantic v2** (`model_config = ConfigDict(extra="forbid", frozen=True)` where appropriate).
- Prefix domain routes under `/v1/` with explicit OpenAPI `summary`, `response_model`, and typed error codes (`400`/`404`/`422`/`429`).
- Never silently swallow exceptions; return structured RFC 9457 / JSON error payloads containing `error_code`, `message`, and `request_id`.
- Bound request payload sizes and pagination (`limit <= 1000`) to prevent unbounded memory consumption.

---

## 3. Observability & Operations
- **Structured JSON Logging:** One JSON object per stdout line containing `timestamp` (UTC ISO-8601), `level`, `service`, `request_id`, `route`, `duration_ms`, and `event`. Never log secrets, API keys, raw PII, or full unredacted user documents.
- **Required Endpoints on Every Service:**
  - `GET /health` → HTTP `200` with `{"status": "ok", "service": "<name>", "version": "<semver>", "checks": {...}}` (returns `503` if required backing DB/artifact check fails).
  - `GET /metrics` → Prometheus/OpenMetrics text exposition including request count, latency histogram/summary, error count, and at least 1 domain counter (e.g., anomalies detected, payloads healed, claims audited).
- **Graceful Shutdown & Container Security:** Non-root UID inside `Dockerfile`, `no-new-privileges:true` in `docker-compose.yml`, pinned base minor tag (`python:3.12-slim`), and `HEALTHCHECK` aligned with `/health`.

---

## 4. Testing & Performance Verification
- **Unit & Integration (`pytest`):** All tests import from `src/<pkg_name>`. Minimum coverage target: **≥85%** on core domain modules.
- **Property-Based (`hypothesis`):** Every numerical, parser, schema, or state-machine module ships Hypothesis tests asserting core invariants (idempotency, conservation of sums, monotonicity, zero-crash on fuzz strings, clamped bounds).
- **Static Quality Gates (Zero Errors):**
  - `ruff check src tests` (line length 100, `E`, `F`, `I`, `B`, `UP`, `SIM`, `S` security subset)
  - `mypy --strict src` (complete type annotations, zero untyped defs)
- **Load Testing (`locustfile.py`):** Every service ships a runnable Locust profile exercising `/health` and primary compute endpoints with documented SLO targets (`p95 < 250 ms` under baseline container load, `< 0.5%` 5xx error rate).

---

## 5. Large-Scale Local Datasets (`scripts/build_scale_artifacts.py`)
- Scale datasets (**500 MB – 3 GB** full corpora for enterprise stress runs) are generated deterministically via seeded RNG inside `artifacts/` with **3 mandatory CLI profiles**:
  - `--profile smoke`: fast CI/local check (< 5 MB, completes in seconds).
  - `--profile standard`: reproducible benchmark dataset (150–350 MB, typical dev machine).
  - `--profile enterprise`: full-scale stress corpus (500 MB – 3 GB SQLite / DuckDB / Parquet / JSONL).
- **`artifacts/`, `*.db`, `*.duckdb`, `*.sqlite*`, `*.parquet`, `*.tar.gz`, and `*.tar.zst` MUST remain gitignored** so GitHub's 100 MB single-file limit and Vercel build size limits are never violated.
- Committed fixtures in `data/` must stay **< 1 MB** total per service so cloning and CI stay fast.

---

## 6. Clean Codebase Size Target (`1.0 MB – 5.0 MB` Zero Filler)
- Each of the 7 independent repositories/services targets **1.0 MB – 5.0 MB** of genuine, zero-filler clean source code (`.py`, `.html`, `.css`, `.js`, `.sql`, `.yaml`, `.yml`, `.json`, `.cpp`, `.h`, `.hlsl`, `.ush`, `.verse`, `.md`, `Dockerfile`, `Makefile`), verified via:
  ```bash
  python3 scripts/measure_codebase.py
  ```
- No generated blobs, duplicated root scripts, or synthetic padding may be used to meet size targets.

---

## 7. Standalone Product Rule (Strict)
- Every one of the 7 engineering projects (`tools/*` and `suites/*`, plus any mirrored standalone GitHub repository) **must read strictly as an independent, production-grade open-source software product**.
- **Prohibited inside individual project repos:** Do NOT mention `"portfolio"`, `"tanzeel-portfolio-vault"`, or `"showcase"` inside their `README.md`, source code, docstrings, CLI help/output, API responses/OpenAPI metadata, Docker configs, docs, or UI headers.
- Only the root Vercel-hosted hub (`index.html`, `resume.html`, root `README.md`, `MIGRATION_MAP.md`) references the overarching showcase vault.

---

## 8. Privacy, Security & Attribution Guardrails
- No hardcoded secrets, tokens, DOBs, alternate emails, or personal phone numbers in committed source, tests, or fixtures.
- Clearly distinguish **verified resume facts** from **synthetic/example benchmark datasets** in hub metadata and synthetic dataset READMEs.
- No `eval()`, `exec()`, unsafe `pickle.load()`, or shell-interpolated `subprocess(..., shell=True)` calls.
- All SQLite/SQL/DuckDB queries must use parameterized placeholders (`?` / named params); dynamic identifiers must be allowlisted.

---

## 9. Pre-Commit / CI Checklist
```bash
make lint          # ruff check across all tools/ and suites/
make typecheck     # mypy --strict across all src/ packages
make test          # pytest across all services
make measure       # scripts/measure_codebase.py (verify 1.0–5.0 MB clean code target)
make scale-smoke   # rebuild tiny smoke artifacts locally (gitignored)
make scale-data    # rebuild standard benchmark artifacts locally (gitignored)
make verify-vault  # integrity check (updated in Step 9 for removed downloads/*.zip)
```
