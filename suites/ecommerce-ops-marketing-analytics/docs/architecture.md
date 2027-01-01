# Architecture Overview

- `src/ecom_ops/support/` — Multi-class ticket triage (`triage.py`), calibrated logistic SLA predictor (`sla.py`), and Indian Consumer Rights refund/dark-pattern evaluator (`refund_policy.py`).
- `src/ecom_ops/marketing/` — 5-model attribution (`attribution.py`), frequentist + Bayesian A/B + SRM (`experimentation.py`), CM1/CM2/CM3 unit economics (`unit_economics.py`), and promotional copy auditor (`compliance.py`).
- `src/ecom_ops/warehouse/` — Dual SQLite WAL (OLTP) + DuckDB over Arrow (OLAP) executing reusable models in `sql/`.
- `src/ecom_ops/api/` & `sdk/` — FastAPI server on port `8006` with OpenAPI 3.1, Prometheus `/metrics`, JSON logging, and typed sync/async `httpx` SDK.
- `web/` + `index.html` — 4-tab offline-ready Precision Editorial Ops & Growth Dashboard.
