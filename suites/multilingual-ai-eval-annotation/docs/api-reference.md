# API Reference

OpenAPI 3.1 schema lives at `openapi/openapi.json` (and live at `/openapi.json`, `/docs`, `/redoc`). Pydantic JSON Schemas live under `schemas/`.

## Core Endpoints (`:8005`)

- `GET /health` & `GET /metrics` — Readiness probe and Prometheus OpenMetrics exposition.
- `POST /v1/annotations/rating` — Score rubric axes, check hard-fail safety gates & speeding, persist to SQLite WAL.
- `POST /v1/annotations/pairwise` — Persist pairwise preference vote and return updated Elo + Bradley-Terry leaderboard.
- `GET /v1/leaderboard` & `GET /v1/annotators/health` — Query leaderboard and SQL view `v_annotator_health`.
- `POST /v1/iaa` & `POST /v1/adjudicate` — Compute Cohen/Fleiss/Krippendorff IAA and consensus adjudication.
- `GET /v1/rubrics` — List built-in YAML rubrics.
- `GET /v1/export/{dataset}?fmt=jsonl|csv` — Stream RLHF datasets (`ratings`, `pairwise`, `coding`).
- `POST /v1/coding/grade` — Run AST/rubric + API grounding + optional isolated Python sandbox.
- `POST /v1/multilingual/audit` — Run EN/HI/MR script profile, CMI, and parity verification.
- `POST /v1/pipelines/{guardrails,token-budget}` & `GET /v1/pipelines/{review-trace,regression-matrix,meta}`.
