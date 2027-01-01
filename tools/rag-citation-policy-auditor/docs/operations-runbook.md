# Operations Runbook

## Environment Variables
- `PORT` (default `8003`), `HOST` (`0.0.0.0`), `LOG_FORMAT` (`json`), `LOG_LEVEL` (`INFO`)
- `SQLITE_PATH` (default `artifacts/audit_store.db`; Docker volume `/data/audit_store.db`)
- `POLICIES_DIR` (default `policies/`), `MIGRATIONS_DIR` (default `migrations/`)
- `DEFAULT_OVERLAP_THRESHOLD` (`0.45`), `CORS_ORIGINS` (`*`)

## Deploy & Scale
```bash
docker compose up --build -d
kubectl apply -f infra/k8s/manifests.yaml
helm upgrade --install rag-auditor infra/helm/rag-auditor --namespace rag-auditor --create-namespace
```

## Load Testing
```bash
.venv/bin/locust -f locustfile.py --host http://127.0.0.1:8003 --headless -u 30 -r 6 -t 30s
```

## Alert Response
- `AuditorHigh5xxRate`: Inspect structured JSON logs filtered by `request_id`; confirm SQLite volume write permissions.
- `AuditorPolicyBlockSpike`: Drill down via `GET /v1/trends` and `GET /v1/history?status=BLOCK` to distinguish upstream prompt drift from dark-pattern regressions.
