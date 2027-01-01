# Operations Runbook — `upi-expense-reconciler`

## Startup & Verification
```bash
# Local development server
PYTHONPATH=src uvicorn upi_reconciler.api.app:create_app --factory --host 127.0.0.1 --port 8001

# Containerized stack with optional Prometheus
docker compose --profile monitoring up --build -d
curl -fsS http://127.0.0.1:8001/health | jq .
curl -fsS http://127.0.0.1:8001/metrics | head -n 25
```

## Alert Response Playbook

### `ReconcilerHighErrorRate` (`> 1%` 5xx for 5m)
1. Filter structured JSON stdout logs by `"level": "ERROR"` and correlate using `request_id` (`X-Request-ID`).
2. Check SQLite volume permissions (`ARTIFACTS_DIR=/app/artifacts`, UID `1001`) and disk space (`df -h`).
3. Verify schema migration state via `sqlite3 artifacts/ledger.sqlite3 "SELECT * FROM schema_migrations;"`.

### `ReconcilerPendingVsSettledSpike`
1. Query `GET /v1/anomalies?code=PENDING_VS_SETTLED&severity=CRITICAL&limit=50`.
2. Group affected settlements by issuing bank using `GET /v1/analytics/sla`.
3. Hold automated refund/payout confirmations until acquiring bank clears the T+1 settlement batch.

### `ReconcilerQuarantineSurge`
1. Run `upi-reconcile profile --file <export.csv> --kind bank` to inspect `missing_columns`, `extra_columns`, and null rates.
2. Check `SELECT institution, reason, COUNT(*) FROM quarantine_rows GROUP BY 1,2 ORDER BY 3 DESC;`.
3. Update institution column alias map in `src/upi_reconciler/parsers/` if bank export headers changed.

## Backup & Scale Regeneration
- Scale artifacts in `artifacts/` are strictly reproducible via `python scripts/build_scale_artifacts.py --profile standard`.
- Back up transactional `ledger.sqlite3` safely with `sqlite3 ledger.sqlite3 ".backup 'ledger_backup.sqlite3'"`.
