# Threat Model & Security Controls

## Trust Boundaries
1. **Untrusted statement uploads** (`CSV` / `TSV` / `JSON` via CLI or `POST /v1/reconcile/upload`)
2. **REST API surface** (FastAPI `:8001`)
3. **Storage engines** (SQLite WAL ledger, DuckDB Parquet reader)

## Controls Implemented
| Risk | Mitigation |
| :--- | :--- |
| Memory exhaustion / DoS uploads | `PayloadLimitMiddleware` enforces `MAX_UPLOAD_BYTES` (default 25 MB, returns HTTP `413`). JSON arrays bounded (`max_length=25_000`) and pagination capped (`limit <= 1000`). |
| SQL injection | 100% parameterized queries (`?` placeholders) across SQLite & DuckDB; dynamic view names checked against strict allowlist (`v_open_anomalies`, `v_monthly_net`, `v_merchant_cohorts`). |
| XSS in HTML exports | All dynamic strings escaped with `html.escape()` in `reporters.to_html()`; workbench UI escapes all fields before rendering DOM markup. |
| Container privilege escalation | Multi-stage `Dockerfile` runs as non-root UID/GID `1001` (`reconciler`), K8s sets `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `NetworkPolicy`, and Compose sets `no-new-privileges:true`. |
| Supply-chain / deserialization | Zero `pickle`, `eval`, `exec`, or `shell=True`. Migration runner validates SHA-256 checksums for every `.sql` file. |
| Sensitive data exposure | Structured JSON logs exclude raw statement bodies, account numbers, and secrets. Personal phone numbers and credentials are never stored in fixtures or logs. |
