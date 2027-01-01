# Changelog

## 3.0.0

- Upgraded `src/token_studio/` with modular `color_science/` (WCAG 2.1, APCA-W3 0.0.98G, OKLCH binary-search remediation, Viénot 1999 linear-RGB CVD matrices, OKLab `ΔE` collision auditing), `validators/` (focus rings, keyboard traps, ARIA, touch targets, fluid `clamp()`, photosensitivity `< 3 Hz` flash checks), and `exporters/` (W3C DTCG alias graph + 9 targets including CSS `light-dark()`, Figma Variables, and Unreal Slate/UMG JSON & INI).
- Added 4 production DTCG presets covering Game HUD, Editorial SaaS, CVD-safe status tokens, and Error/Refund timeline states.
- Refactored root `wcag_audit.py` into a thin single-source-of-truth wrapper importing exclusively from `src/token_studio/`.
- Added FastAPI backend on port `8004` with Prometheus `/metrics`, `X-Request-ID`, structured JSON logging, 8 MiB payload cap, OpenAPI 3.1 + JSON Schemas, and sync/async typed `httpx` SDK.
- Built standalone Precision Editorial browser Studio & Accessible Component Gallery (`index.html` + `web/`) working both offline and against live FastAPI.
- Added Hypothesis property tests, `>= 90%` branch-coverage pytest suite, Locust load script, multi-stage non-root Dockerfile, Kubernetes/Helm/Prometheus/Grafana manifests, CI workflow, reproducible benchmark runner, and 3-tier scale artifact builder.
