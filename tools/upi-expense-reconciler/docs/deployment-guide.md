# Deployment Guide

## 1. Local Docker Compose
```bash
docker compose up --build -d
curl -fsS http://127.0.0.1:8001/health
```

## 2. Production Kubernetes (Helm)
```bash
helm upgrade --install reconciler ./infra/helm/upi-reconciler \
  --namespace fintech-reconciler \
  --create-namespace \
  --set replicaCount=3 \
  --set config.logLevel=INFO \
  --set ingress.enabled=true
```

## 3. Environment Configuration
| Variable | Default | Description |
| :--- | :--- | :--- |
| `SERVICE_NAME` | `upi-expense-reconciler` | Emitted in `/health` and structured JSON logs |
| `APP_ENV` | `development` | Environment label (`development`, `staging`, `production`) |
| `PORT` | `8001` | Uvicorn listening port |
| `LOG_FORMAT` | `json` | `json` (stdout structured) or `text` |
| `ARTIFACTS_DIR` | `artifacts` | Directory containing SQLite ledger and optional Parquet warehouse files |
| `LEDGER_DB_PATH` | `artifacts/ledger.sqlite3` | Explicit SQLite WAL database path |
| `MAX_UPLOAD_BYTES` | `26214400` | Combined CSV/TSV/JSON multipart upload cap (25 MiB) |
| `DUPLICATE_WINDOW_MINUTES` | `30` | Sliding window for duplicate debit velocity checks |
| `FUZZY_WINDOW_MINUTES` | `120` | Time window for fuzzy merchant/amount matching |
| `ROUNDING_TOLERANCE_INR` | `0.05` | Tolerance separating `ROUNDING_DIFF` from `AMOUNT_MISMATCH` |
| `SETTLEMENT_SLA_HOURS` | `48.0` | Maximum allowed settlement lag before `SLA_BREACH` |
| `HIGH_VALUE_THRESHOLD_INR` | `10000.0` | Review alert threshold for high-value debits |

## 4. Scaling Notes
- **Stateless API workers** can scale horizontally behind Kubernetes HPA when mounted against read-only Parquet snapshots (`upi_transactions.parquet`, `bank_settlements.parquet`) for DuckDB analytics.
- For high-concurrency multi-writer OLTP writes (>500 writes/sec across multiple pods), swap `SqliteLedger` with a PostgreSQL adapter preserving the idempotent `batch_id` contract.
- Run `locust -f locustfile.py --host http://127.0.0.1:8001 --headless -u 50 -r 10 -t 30s` to verify `p95 < 250 ms` SLO before promoting new releases.
