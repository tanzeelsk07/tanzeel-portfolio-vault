# API Reference (OpenAPI 3.1)

Base URL: `http://127.0.0.1:8003` · Spec: [`../openapi/openapi.json`](../openapi/openapi.json)

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Readiness status with pack, rule, and persisted audit counts |
| `GET` | `/metrics` | Prometheus OpenMetrics counters and latency summaries |
| `POST` | `/v1/audit` | Single multilingual grounding + policy audit (optional SQLite persistence) |
| `POST` | `/v1/audit/batch` | Batch audit up to 500 items |
| `GET` | `/v1/audits/{audit_id}` | Fetch persisted audit record by ID |
| `GET` | `/v1/audits/{audit_id}/report?fmt=html\|md\|json` | Export compliance report |
| `GET` | `/v1/policies` | List loaded YAML/JSON policy packs |
| `GET` | `/v1/policies/{pack_id}` | Inspect one policy pack and all rules |
| `POST` | `/v1/policies/validate` | Validate custom Policy DSL JSON payload |
| `GET` | `/v1/history` | Filter persisted runs by `language`, `status`, `limit`, `offset` |
| `GET` | `/v1/trends?days=30` | Daily compliance trends from SQLite analytical view |
