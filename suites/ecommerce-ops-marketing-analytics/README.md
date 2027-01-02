# E-Commerce Ops & Marketing Analytics

Production platform uniting customer support triage, SLA breach prediction, Indian Consumer Rights refund & marketing-copy compliance, DuckDB/SQLite WAL warehousing, 5-model multi-touch attribution, and frequentist + Bayesian A/B experimentation.

[![CI](https://github.com/tanzeelsk07/ecommerce-ops-marketing-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/tanzeelsk07/ecommerce-ops-marketing-analytics/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat-square)](./pyproject.toml)
[![Ruff](https://img.shields.io/badge/Code_Style-ruff-d7ff64?style=flat-square)](./ruff.toml)
[![mypy strict](https://img.shields.io/badge/Types-mypy_strict-2a6db0?style=flat-square)](./pyproject.toml)
[![Branch Coverage](https://img.shields.io/badge/Branch_Coverage-95.3%25-067647?style=flat-square)](./tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-067647?style=flat-square)](./LICENSE)
[![Scale Dataset v1.0.0](https://img.shields.io/badge/Release-Scale_Dataset_v1.0.0-6e40c9?style=flat-square)](https://github.com/tanzeelsk07/ecommerce-ops-marketing-analytics/releases/tag/v1.0.0)
[![Live Workbench](https://img.shields.io/badge/Live_Workbench-Open_App-0f62fe?style=flat-square)](https://tanzeelhussain.vercel.app/workbenches/ecom-ops)

## Capabilities

- **Support Triage & SLA Risk (`support/`):** Explainable 6-class intent & urgency classifier (`DELIVERY_DELAY`, `WRONG_OR_DAMAGED_ITEM`, `REFUND_PENDING`, `FRAUD_OR_CHARGEBACK`, `WARRANTY_CLAIM`, `ACCOUNT_OR_PAYMENT`) with secondary-intent tracking and calibrated logistic SLA breach prediction.
- **Consumer Rights & Marketing Compliance (`policies/`):** YAML-driven evaluator aligned with Indian Consumer Protection (E-Commerce) Rules (refund SLA window, defective/counterfeit non-refusal guardrails, cancellation fee caps, dark-pattern flags, grievance ack/resolution windows) plus marketing copy checks (fake urgency timers, lowest-price claims, discount anchors, hidden T&C asterisks).
- **Dual Warehouse (`warehouse/`, `migrations/`, `sql/`):** SQLite WAL operational ledger feeding in-memory **DuckDB** via Arrow to run reusable SQL models (`cohort_retention.sql`, `rfm_segmentation.sql`, `unit_economics.sql`, `multi_touch_attribution.sql`).
- **Multi-Touch Attribution (`marketing/attribution.py`):** First-Touch, Last-Touch, Linear, Time-Decay, and Position-Based (U-Shaped 40/20/40) across `upi`, `meta_ads`, `google_search`, `email`, `whatsapp_crm`, and `organic` with strict revenue conservation (`< 1e-9` error).
- **A/B Experimentation & SRM (`marketing/experimentation.py`):** Two-proportion z-test, Welch's t-test, 95% CIs, MDE/power sample-size calculator, chi-square Sample Ratio Mismatch detector, and Bayesian Beta-Binomial `P(treatment > control)` + expected loss.
- **Unit Economics (`marketing/unit_economics.py`):** Exact CM1/CM2/CM3 contribution-margin waterfall, CAC, LTV, and LTV/CAC ratio.
- **FastAPI Service (:8006), Typed SDK, CLI & 4-Tab Dashboard:** Static offline-ready browser workbench upgrading seamlessly to live FastAPI.

## Architecture

```mermaid
flowchart LR
  UI["4-Tab Ops & Growth Dashboard (Offline + :8006)"] --> API["FastAPI (:8006) / CLI / httpx SDK"]
  API --> SUP["Support Triage · SLA Predictor · Consumer Rights"]
  API --> MKT["Attribution (5 Models) · A/B + SRM · Copy Audit · Unit Economics"]
  SUP & MKT --> SQLITE[("SQLite WAL Store (OLTP)")]
  SQLITE --> DUCK["DuckDB + Arrow (sql/*.sql OLAP Models)"]
  API --> OBS["Prometheus /metrics + Structured JSON Logs"]
```

## Quickstart

```bash
pip install -e ".[dev]"

ecom-ops triage --body "Refund reversal still pending after 8 days" --tier vip --value 4200
ecom-ops compliance --text "Offer expires in 30 seconds! Guaranteed lowest price."
ecom-ops ab-test --c-vis 5000 --c-conv 240 --t-vis 5050 --t-conv 310
ecom-ops unit-economics --gross 1000000 --cogs 440000 --shipping 88000 --mkt 165000 --customers 250

# Launch FastAPI service + dashboard on http://127.0.0.1:8006
ecom-ops serve --host 127.0.0.1 --port 8006
```

Or run via Docker Compose: `docker compose up --build`.

## Reproducible 4-Pillar Benchmarks

Executed via `python scripts/run_benchmark.py` (`data/` = `938.9 KiB`, peak RSS **`120.79 MB`**):

1. **Support Triage & SLA Breach (`n = 450` noisy multi-intent tickets):**
   - Intent Macro-F1: **`0.9002`**
   - SLA Breach: `precision = 0.7987`, `recall = 0.9535`, `F1 = 0.8693`, `FPR = 0.3229`
2. **Consumer Rights Refund & Marketing Copy Compliance (`n = 14`):**
   - `precision = 1.0`, `recall = 1.0`, `F1 = 1.0`, `FPR = 0.0` (WARN-tier discount anchors / asterisks intentionally stay non-blocking).
3. **Attribution Conservation & SRM (`n = 750` journeys × 5 models, `40` A/B runs):**
   - Max revenue conservation error: **`1.3970e-09`** (`< 1e-8`)
   - SRM Detection: `precision = 1.0`, `recall = 1.0`, `F1 = 1.0`, `FPR = 0.0` (`40` full A/B runs incl. Beta-Binomial sampling in `399.28 ms`).
4. **DuckDB Analytical Query Latency (over Arrow from SQLite WAL):**

| SQL Model | Rows | p50 (ms) | p95 (ms) |
| --- | ---: | ---: | ---: |
| `cohort_retention` | 15 | 71.60 | 94.31 |
| `rfm_segmentation` | 3 | 67.81 | 71.24 |
| `unit_economics` | 6 | 62.50 | 65.85 |
| `multi_touch_attribution` | 6 | 64.62 | 67.02 |

## Multi-Tier Scale Artifacts (`artifacts/`)

| Profile | Rows | JSONL | Parquet | DuckDB | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| `smoke` (verified on disk) | 210,000 | 53.80 MB | 4.39 MB | 4.76 MB | **62.95 MB** |
| `standard` (`--plan-only`) | 3,000,000 | ~766.75 MB | ~62.94 MB | ~68.66 MB | **~898.36 MB** |
| `enterprise` (`--plan-only`) | 6,000,000 | ~1,533.51 MB | ~125.89 MB | ~137.33 MB | **~1,796.72 MB** |

## Documentation

- [Architecture](docs/architecture.md) · [Support & Consumer Rights](docs/support-and-compliance.md) · [Marketing & Attribution](docs/marketing-and-ab.md) · [Warehouse & SQL Models](docs/warehouse-sql.md)
- [API Reference](docs/api-reference.md) · [SDK Guide](docs/sdk-guide.md) · [Benchmarks](docs/benchmarks.md) · [Operations Runbook](docs/operations-runbook.md) · [Threat Model](docs/threat-model.md)
- ADRs: [0001 Dual SQLite + DuckDB Warehouse](docs/adrs/0001-dual-sqlite-duckdb-warehouse.md), [0002 Revenue-Conserving Attribution](docs/adrs/0002-revenue-conserving-attribution.md), [0003 SRM + Bayesian A/B Gate](docs/adrs/0003-srm-and-bayesian-ab.md)

## License

MIT License — see `LICENSE`.
