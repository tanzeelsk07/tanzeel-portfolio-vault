# Operations Runbook

- Service port: `8006` (`GET /health`, `GET /metrics`).
- Persistent volume: Mount `/app/artifacts` for SQLite WAL ledger (`ecom_ops.db`).
- Load test: `locust -f locustfile.py --host http://127.0.0.1:8006 --users 40 --spawn-rate 8`
