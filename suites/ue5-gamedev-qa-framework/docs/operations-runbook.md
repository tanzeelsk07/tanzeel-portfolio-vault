# Operations Runbook

## Running Locally
- `make serve` starts Uvicorn on `0.0.0.0:8007`.
- `docker compose up --build -d` builds the non-root multi-stage container with `/health` check and mounts `./artifacts`.

## Observability Signals
- **Metrics (`/metrics`):**
  - `ue5_qa_http_requests_total{method,path,status}`
  - `ue5_qa_http_request_duration_ms_sum` / `_count`
  - `ue5_qa_frames_analyzed_total`
  - `ue5_qa_rubric_scans_total`
  - `ue5_qa_regressions_failed_total`
- **Structured Logs:** JSON lines with `timestamp`, `level`, `logger`, `message`, and `request_id` (propagated via `X-Request-ID`).

## Incident Triage
1. **Elevated `Ue5RegressionGateFailures`:** Fetch candidate JSON trace from CI artifact storage, inspect `deltas[]` for `p95_frame_time_ms` or `hitch_count` spikes, and verify GC pause vs PSO compile counts.
2. **High memory or OOM on large trace uploads:** Tune `MAX_UPLOAD_BYTES`, run bulk trace analytics offline through `scripts/build_scale_artifacts.py` + DuckDB Parquet scans rather than posting multi-million-row payloads over HTTP.
