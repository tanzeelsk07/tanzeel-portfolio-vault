# API Reference

The FastAPI service exposes OpenAPI 3.1 schema at `/openapi.json`, interactive Swagger UI at `/docs`, and ReDoc at `/redoc`. A checked-in copy lives at `openapi/openapi.json` alongside JSON Schemas under `schemas/`.

## Endpoints

- `GET /health` — Readiness/liveness check returning loaded preset count and supported color spaces.
- `GET /metrics` — Prometheus OpenMetrics exposition (`token_studio_http_requests_total`, duration summary, errors, remediations, exports).
- `POST /v1/audit` — Full pairwise WCAG 2.1 + APCA `Lc` palette audit.
- `POST /v1/remediate` — OKLCH perceptual auto-remediation with `target_wcag`, optional `target_apca`, and `lock_chroma`.
- `POST /v1/cvd/audit` — Linear-RGB CVD simulation across 4 modes and pairwise OKLab `ΔE` collision listing.
- `POST /v1/export` — Parse flat/nested W3C DTCG JSON and emit one of 9 target formats.
- `GET /v1/presets` / `GET /v1/presets/{preset_id}` — List and fetch built-in token presets.
- `POST /v1/ux/audit` — Evaluate focus rings, keyboard traps, ARIA, touch targets, fluid typography, and motion safety.

## Error Envelope

All domain errors (`TokenStudioError`) and payload-limit rejections (`HTTP 413`, 8 MiB cap) return:

```json
{
  "error_code": "INVALID_COLOR",
  "message": "Expected 3- or 6-digit hex color, got 'nope'",
  "request_id": "6c4e8a..."
}
```
