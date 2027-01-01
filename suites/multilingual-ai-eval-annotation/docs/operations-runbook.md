# Operations Runbook

- Default bind: `0.0.0.0:8005`
- Health probe: `GET /health` reports `rubrics_loaded` and live SQLite row counts.
- Metrics: `GET /metrics` scraped every `15s` via `infra/monitoring/prometheus.yml`.
- SQLite WAL storage: Mount persistent volume at `/app/artifacts` (configured in `docker-compose.yml`).
- Load test: `locust -f locustfile.py --host http://127.0.0.1:8005 --users 40 --spawn-rate 8`
