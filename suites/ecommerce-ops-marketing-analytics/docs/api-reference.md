# API Reference (`:8006`)

OpenAPI 3.1 lives at `openapi/openapi.json` and `/docs`. JSON Schemas live under `schemas/`.

- `GET /health` & `GET /metrics`
- `POST /v1/support/triage`, `POST /v1/support/sla`, `POST /v1/support/refund-check`, `GET /v1/policies`
- `POST /v1/marketing/compliance`, `POST /v1/marketing/attribution`, `POST /v1/marketing/ab-test`, `POST /v1/marketing/unit-economics`
- `GET /v1/warehouse/analytics/{model_name}` (`cohort_retention`, `rfm_segmentation`, `unit_economics`, `multi_touch_attribution`)
