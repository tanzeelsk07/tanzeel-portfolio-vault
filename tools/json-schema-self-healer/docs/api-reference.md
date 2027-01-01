# API Reference (OpenAPI 3.1)

Base URL (default): `http://127.0.0.1:8002`  
Interactive Swagger UI: `/docs` · Machine-readable contract: [`../openapi/openapi.json`](../openapi/openapi.json)

## Headers

- `X-Request-ID`: Optional caller correlation ID echoed on every response. Generated automatically if omitted.
- `Content-Type`: `application/json`

## Endpoints

### `GET /health`
Returns service status, version (`3.0.0`), and readiness counts (`presets_loaded`, `taxonomies_registered`, `max_nest_depth`, `default_policy`).

### `GET /metrics`
Prometheus OpenMetrics text format exposing:
- `healer_http_requests_total{method,route,status}`
- `healer_http_request_duration_seconds_{sum,count}{method,route}`
- `healer_http_errors_total{method,route}`
- `healer_outcomes_total{policy,outcome}`
- `healer_repairs_total{kind}`

### `POST /v1/heal`
Request body (`HealRequest`):
```json
{
  "raw": "```json\n{tool: 'lint', severity: 'CRITCAL', line: '42', fix: 'Guard ptr'}\n```",
  "schema": { "type": "object", "required": ["tool", "severity", "line", "fix"] },
  "policy": "permissive",
  "include_diff": true,
  "include_patch": true
}
```
Response (`HealResponse`) includes `ok`, `status` (`valid | repaired | schema_invalid | unrecoverable`), `confidence`, `repairs`, ordered `trace`, `diagnostics`, `schema_errors`, `parsed`, `repaired_text`, `diff`, `patch` (RFC 6902), and `processing_ms`.

### `POST /v1/heal/batch`
Processes `1` to `5,000` raw string payloads against an optional schema and returns aggregate counts plus per-payload `HealResponse` entries.

### `POST /v1/validate`
Validates already-parsed JSON `data` against a Draft 2020-12 `schema` without healing mutations.

### `POST /v1/eval/coding`
Scores `1` to `2,000` multi-candidate coding-AI samples against built-in presets, returning unbiased `pass@k` for raw vs healed candidates and a per-taxonomy lift breakdown.

### `GET /v1/presets` & `GET /v1/presets/{preset_name}`
Returns the 4 built-in Draft 2020-12 schemas (`defect_report`, `sql_query_call`, `cpp_patch_envelope`, `python_eval_result`). Returns HTTP `404` (`PRESET_NOT_FOUND`) for unknown names.

### `GET /v1/taxonomies`
Lists all 12 adversarial corruption taxonomies partitioned into `recoverable` (9) and `unrecoverable` (3).

## Error Codes

| HTTP | `error_code` | Trigger |
|---:|---|---|
| `400` | `NESTING_DEPTH_EXCEEDED` | Input nesting exceeds `MAX_NEST_DEPTH` |
| `400` | `SCHEMA_RESOLUTION_ERROR` | External `$ref` URI, missing fragment, or circular `$ref` |
| `404` | `PRESET_NOT_FOUND` | Unknown preset identifier |
| `413` | `PAYLOAD_TOO_LARGE` | Request body exceeds middleware byte limit |
| `422` | *(FastAPI validation)* | Invalid Pydantic request contract or unknown field |
