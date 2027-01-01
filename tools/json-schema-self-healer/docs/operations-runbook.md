# Operations Runbook

## Service Configuration

| Env Var | Default | Description |
|---|---|---|
| `SERVICE_NAME` | `json-schema-self-healer` | Service identifier in `/health` and JSON logs |
| `APP_ENV` | `development` | Runtime label (`development`, `staging`, `production`) |
| `HOST` | `0.0.0.0` | Bind interface |
| `PORT` | `8002` | HTTP port |
| `LOG_LEVEL` | `INFO` | Python logging level |
| `LOG_FORMAT` | `json` | `json` (structured) or `text` |
| `MAX_INPUT_BYTES` | `2097152` | Per-payload byte limit (middleware caps body at 4x / min 4 MiB) |
| `MAX_NEST_DEPTH` | `64` | Recursive-descent nesting bomb limit (`4..256`) |
| `DEFAULT_POLICY` | `strict` | Default healing policy metadata |
| `CORS_ORIGINS` | `*` | Comma-separated allowed CORS origins |

## Deployment

### Docker Compose
```bash
docker compose up --build -d
curl -fsS http://127.0.0.1:8002/health
```

### Kubernetes & Helm
```bash
# Raw manifests (Deployment + Service + HPA + PDB + NetworkPolicy)
kubectl apply -f infra/k8s/manifests.yaml

# Helm chart
helm upgrade --install json-healer infra/helm/json-healer --namespace json-healer --create-namespace
```

### Load Testing (Locust)
```bash
.venv/bin/locust -f locustfile.py --host http://127.0.0.1:8002 --headless -u 40 -r 8 -t 30s
```

## Alert Response

1. **`HealerHigh5xxRate` (>1% over 5m):** Query structured JSON logs by `level="ERROR"` and `request_id`. Check for unexpected schema payloads or memory limits.
2. **`HealerHighMeanLatency` (>50ms on `/v1/heal`):** Inspect payload size distribution and confirm callers disable `include_diff` on bulk batch calls.
3. **`HealerUnrecoverableSpike` (>45% over 10m):** Review upstream LLM `max_tokens` cutoffs, prompt format drift, or refusal spikes via `healer_repairs_total` and `healer_outcomes_total`.
