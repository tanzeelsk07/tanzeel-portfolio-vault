# API Reference

OpenAPI 3.1 schema is exported to `openapi/openapi.json` and standalone Pydantic JSON Schemas live under `schemas/`.

## Endpoints (Default Port `8007`)

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service status, version, uptime seconds |
| `GET` | `/metrics` | Prometheus text-format exposition metrics |
| `POST` | `/v1/telemetry/analyze` | Analyze `frames[]` for FPS percentiles, 1%/0.1% lows, bottlenecks, and hitches |
| `POST` | `/v1/regression/compare` | Compare `baseline_frames[]` vs `candidate_frames[]` and emit `PASS`/`WARN`/`FAIL` |
| `POST` | `/v1/uefn/audit` | Audit UEFN 100K island memory, client kbps bandwidth, and audio-zone voice peaks |
| `POST` | `/v1/rubric/grade` | Run static C++ (`cpp`) or Verse (`verse`) rubric scan |
| `GET` | `/v1/rubric/rules` | List canonical rubric rules (optional `?language=cpp|verse`) |

## Example Request
```bash
curl -s http://127.0.0.1:8007/v1/rubric/grade \
  -H 'Content-Type: application/json' \
  -d '{"language":"verse","filename":"Shop.verse","code":"loop:\n    set X += 1\n"}'
```
