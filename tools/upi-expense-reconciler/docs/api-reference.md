# REST API Reference

Live interactive OpenAPI 3.1 documentation is served automatically at `/docs` (Swagger UI) and `/redoc`. The static generated specification is versioned at [`openapi/openapi.json`](../openapi/openapi.json).

## Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Liveness & SQLite connectivity check (`200` / `503`) |
| `GET` | `/metrics` | Prometheus OpenMetrics exposition |
| `GET` | `/v1/parsers` | List supported Indian bank & UPI statement parsers |
| `POST` | `/v1/parsers/detect` | Auto-detect institution schema from column headers |
| `POST` | `/v1/reconcile` | Reconcile normalized JSON UPI & bank records |
| `POST` | `/v1/reconcile/upload` | Multipart upload for raw CSV/TSV/JSON statements |
| `GET` | `/v1/batches` | Paginated reconciliation batch history |
| `GET` | `/v1/batches/{batch_id}` | Full batch detail including findings and match links |
| `GET` | `/v1/anomalies` | Filterable anomaly query (`batch_id`, `code`, `severity`, `min_risk`) |
| `GET` | `/v1/anomalies/{finding_id}` | Single anomaly drill-down joined with source UPI & bank rows |
| `POST` | `/v1/quality/profile` | Standalone schema-drift, null-rate, duplicate-UTR & outlier profiler |
| `GET` | `/v1/analytics/cashflow` | DuckDB monthly gross/refund/net INR cashflow |
| `GET` | `/v1/analytics/merchants` | Top merchants ranked by settled debit INR volume |
| `GET` | `/v1/analytics/categories` | Monthly category spend cohorts |
| `GET` | `/v1/analytics/sla` | Issuing-bank settlement lag avg & p95 percentiles |
| `GET` | `/v1/analytics/cohorts` | Anomaly cohorts grouped by code, severity & stage |
| `GET` | `/v1/reports/{batch_id}/export` | Export batch as `json`, `csv`, `md`, or `html` |
