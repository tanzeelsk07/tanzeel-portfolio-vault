# upi-expense-reconciler

Production-grade **Indian UPI & Multi-Bank Settlement Reconciliation Platform** built with Python 3.11+, FastAPI, Pydantic v2, SQLite (WAL ledger with versioned SQL migrations), and DuckDB analytical warehousing.

[![CI](https://github.com/tanzeelsk07/upi-expense-reconciler/actions/workflows/ci.yml/badge.svg)](https://github.com/tanzeelsk07/upi-expense-reconciler/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat-square)](./pyproject.toml)
[![Ruff](https://img.shields.io/badge/Code_Style-ruff-d7ff64?style=flat-square)](./ruff.toml)
[![mypy strict](https://img.shields.io/badge/Types-mypy_strict-2a6db0?style=flat-square)](./pyproject.toml)
[![Branch Coverage](https://img.shields.io/badge/Branch_Coverage-96.0%25-067647?style=flat-square)](./tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-067647?style=flat-square)](./LICENSE)
[![Scale Dataset v1.0.0](https://img.shields.io/badge/Release-Scale_Dataset_v1.0.0-6e40c9?style=flat-square)](https://github.com/tanzeelsk07/upi-expense-reconciler/releases/tag/v1.0.0)
[![Live Workbench](https://img.shields.io/badge/Live_Workbench-Open_App-0f62fe?style=flat-square)](https://tanzeelhussain.vercel.app/workbenches/upi)

---

## Problem Statement
Indian fintech and consumer finance workflows routinely export heterogeneous statement formats across **HDFC, SBI, ICICI, Axis, Kotak, PhonePe, Google Pay, and Paytm** containing IST/UTC timestamp drift, lakh/crore INR formatting, banner headers, malformed rows, duplicate debits, reversed-but-settled transactions, and delayed T+1 settlements. `upi-expense-reconciler` normalizes every export, profiles data quality before matching, executes a deterministic 6-stage reconciliation pipeline with explainable `0–100` risk scores, persists idempotent batches in SQLite, and serves DuckDB OLAP analytics via CLI, typed SDK, REST API, and an interactive workbench UI.

---

## Architecture

```mermaid
flowchart LR
  subgraph Sources["Multi-Bank & UPI Exports"]
    B["HDFC · SBI · ICICI · Axis · Kotak"]
    U["PhonePe · GPay · Paytm · Generic"]
  end
  Sources --> P["parsers/ (IST, INR, quarantine)"]
  P --> Q["quality/ (drift, nulls, outliers)"]
  Q --> E["engine/ (6-stage matcher + risk)"]
  E --> S["SQLite WAL Ledger (migrations 001..004)"]
  S --> D["DuckDB OLAP Warehouse"]
  E --> API["FastAPI :8001 (/v1/*, /health, /metrics)"]
  API --> SDK["Typed httpx SDK (sync + async)"]
  API --> UI["Precision Editorial Workbench (index.html)"]
```

Full architectural notes and ADRs live under [`docs/`](./docs/architecture.md).

---

## Key Capabilities
- **8 Institution Parsers (`src/upi_reconciler/parsers/`):** Auto-detecting CSV/TSV/JSON readers for HDFC, SBI, ICICI, Axis, Kotak, PhonePe, GPay, and Paytm (+ generic fallbacks) with resilient `utf-8-sig`/`cp1252` decoding, banner skipping, IST conversion, INR `Decimal` parsing, and malformed-row quarantine.
- **Automated Data-Quality Profiler (`quality/profiler.py`):** Schema drift, column null-rate matrix, duplicate UTR detection, future/non-monotonic timestamp checks, IQR + modified Z-score outliers, Shannon merchant entropy, and exportable A+–F scorecards.
- **6-Stage Deterministic Reconciliation Engine (`engine/`):** Exact UTR/RRN matching, refund/chargeback pairing, bounded DFS split-payment aggregation, fuzzy amount/time-window/merchant matching, bucketed duplicate debit detection, settlement SLA tracking, and explainable `0–100` risk scores with reason codes.
- **Dual-Engine Storage (`storage/`, `migrations/`, `sql/analytics/`):** Checksum-verified SQLite migrations, idempotent SHA-256 `batch_id` imports, WAL concurrency, and DuckDB Parquet/SQLite OLAP queries.
- **FastAPI REST API, Typed SDK & CLI:** OpenAPI 3.1 service (`/health`, `/metrics`, JSON structured logs, payload guards), synchronous & asynchronous `httpx` SDK (`upi_reconciler.sdk`), and rich CLI (`upi-reconcile` + thin root `reconciler.py` wrapper).
- **Split-Pane Workbench UI (`index.html` + `web/`):** Dark/light Precision Editorial interface running offline in the browser OR connected directly to the live FastAPI server, with responsive container-query tables, SVG charts, anomaly drill-down, CSV/JSON export, and keyboard shortcuts (`j/k`, `/`, `r`, `t`, `?`).

---

## Reproducible Benchmarks (`50,393` Ledger Rows)

```bash
PYTHONPATH=src python3 scripts/run_benchmark.py --rows 25000 --seed 42 --anomaly-rate 0.05
```

| Rows (UPI + Bank) | Processing Time | Throughput | Peak RAM | Precision | Recall | F1 | MCC |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `50,393` | `6,617.78 ms` | **`7,614.8 rows/sec`** | `24.12 MB` | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`1.0000`** |

See [`docs/benchmarks.md`](./docs/benchmarks.md) for scale dataset generation profiles (`smoke`, `standard`, `enterprise` up to 3M+ paired rows).

---

## Quickstart

### 1. Local Install & Test
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make lint typecheck cov
```

### 2. CLI Usage
```bash
# Legacy flags (single source of truth via src/upi_reconciler)
python3 reconciler.py --upi data/sample_upi.csv --bank data/sample_bank.csv --format md

# Modern subcommands
upi-reconcile reconcile --upi data/phonepe_sample.csv --bank data/hdfc_sample.csv --enable-advanced --db artifacts/ledger.sqlite3 --format json
upi-reconcile profile --file data/hdfc_sample.csv --kind bank
upi-reconcile analytics --query cashflow --db artifacts/ledger.sqlite3
upi-reconcile benchmark --rows 10000
```

### 3. Docker & Kubernetes
```bash
docker compose up --build -d
# API docs: http://127.0.0.1:8001/docs | Health: http://127.0.0.1:8001/health | Metrics: http://127.0.0.1:8001/metrics
# Optional Prometheus monitoring stack:
docker compose --profile monitoring up --build -d
```
Kubernetes manifests live in [`infra/k8s/manifests.yaml`](./infra/k8s/manifests.yaml) and the Helm chart in [`infra/helm/upi-reconciler/`](./infra/helm/upi-reconciler/).

### 4. Scale Dataset Profiles (Gitignored `artifacts/`)
```bash
python3 scripts/build_scale_artifacts.py --profile smoke       # 110k paired rows (~50-100 MB)
python3 scripts/build_scale_artifacts.py --profile standard    # 900k paired rows (~500 MB-1 GB)
python3 scripts/build_scale_artifacts.py --profile enterprise  # 3.05M paired rows (~1.0-2.5 GB)
```

---

## Documentation
- [Architecture & Pipeline](./docs/architecture.md)
- [ADRs (`0001`–`0003`)](./docs/adrs/0001-sqlite-duckdb-dual-engine.md)
- [Indian Fintech Edge Cases](./docs/indian-fintech-edge-cases.md)
- [Data Dictionary](./docs/data-dictionary.md)
- [REST API Reference](./docs/api-reference.md)
- [Python SDK Guide](./docs/sdk-guide.md)
- [Operations Runbook](./docs/operations-runbook.md)
- [Threat Model & Security](./docs/threat-model.md)
- [Benchmarks](./docs/benchmarks.md)

## License
MIT — see [`LICENSE`](./LICENSE).
