# Changelog

All notable changes to `json-schema-self-healer` are documented here.

## [3.0.0] - 2026-10-15

### Added
- **Compiler Frontend:** Two-stage fault-tolerant character lexer (`src/json_healer/lexer/`) and recursive-descent parser (`src/json_healer/parser/`) with line/column diagnostics and nesting depth protection.
- **Draft 2020-12 Schema Engine:** Local-only `$ref`/`$defs` resolver with cycle guard, validator (`allOf`/`anyOf`/`oneOf`/`not`, `if`/`then`/`else`, formats, array/object bounds), and policy-aware structural healer (`strict` vs `permissive`).
- **RFC 6902 Patching & Traceability:** Machine-readable JSON Patch emitter/applier with RFC 6901 pointer escaping, unified diffs, and weighted step confidence scores.
- **Coding-AI Tool-Call Evaluator:** Unbiased Codex `pass@k` estimator with 4 built-in presets (`defect_report`, `sql_query_call`, `cpp_patch_envelope`, `python_eval_result`).
- **Streaming API Helper:** `StreamingJsonHealer` for incremental token-by-token LLM output repair.
- **FastAPI Service & Typed SDK:** OpenAPI 3.1 REST API on port `8002` (`/health`, `/metrics`, `/v1/heal`, `/v1/heal/batch`, `/v1/validate`, `/v1/eval/coding`, `/v1/presets`, `/v1/taxonomies`), `X-Request-ID`, structured JSON logging, payload caps, and sync/async `httpx` SDK clients.
- **Precision Editorial Workbench:** Offline-capable & live-FastAPI web UI (`index.html` + `web/`) with light/dark polarity, split-pane editors, RFC 6902 patch tab, trace list, and 12-taxonomy benchmark breakdown.
- **Benchmarks, Scale Profiles & DevOps:** Honest 12-taxonomy adversarial benchmark (`n=1,440`), 3-profile scale artifact builder (`smoke`, `standard`, `enterprise`), Locust load script, Hypothesis fuzz tests (`94%+` branch coverage), multi-stage non-root `Dockerfile`, Kubernetes/Helm manifests, Prometheus alerts, and Grafana dashboard.

### Changed
- Consolidated root `healer.py` into a thin single-source-of-truth wrapper delegating exclusively to `src/json_healer/`.
- Preserved legacy CLI flags (`--input`, `--schema`, `--batch-jsonl`, `--show-diff`) and `heal_payload()` compatibility alongside v3 subcommands (`heal`, `batch`, `validate`, `eval`, `openapi`, `serve`).
