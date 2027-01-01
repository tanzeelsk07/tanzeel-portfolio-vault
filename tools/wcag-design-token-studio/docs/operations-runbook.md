# Operations Runbook

## Service Ports & Health Probes

- Default bind: `0.0.0.0:8004`
- Liveness / Readiness: `GET /health` returns HTTP `200` with `presets_loaded >= 1`
- Metrics scrape: `GET /metrics` every `15s` (see `infra/monitoring/prometheus.yml`)

## Alert Triage

- **`TokenStudioHighErrorRate` (> 2% HTTP 5xx for 5m):** Inspect structured JSON logs filtered by `request_id` (`X-Request-ID` response header).
- **`TokenStudioHighLatency` (> 150ms avg for 5m):** Check oversized `/v1/audit` palette sizes (pair count grows `O(N^2)`). Scale replicas via Kubernetes HPA (`infra/k8s/manifests.yaml`).

## Load Testing

```bash
locust -f locustfile.py --host http://127.0.0.1:8004 --users 50 --spawn-rate 10
```
