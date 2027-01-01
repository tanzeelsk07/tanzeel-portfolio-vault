# Architecture Overview

`wcag-design-token-studio` follows a clean layered Python `src/` architecture with a single source of truth shared across CLI, Python SDK, FastAPI service, and offline browser mirrors.

## Module Boundaries

- `src/token_studio/color_science/` — Pure, deterministic, zero-I/O algorithms (`conversions.py`, `wcag.py`, `apca.py`, `remediation.py`, `cvd.py`).
- `src/token_studio/validators/` — Structural accessibility rule checks (`ux_accessibility.py`).
- `src/token_studio/exporters/` — DTCG AST flattening, alias cycle detection, preset discovery, and 9 code/config emitters.
- `src/token_studio/engine.py` — Backward-compatible facade re-exporting unified algorithms for legacy callers and `wcag_audit.py`.
- `src/token_studio/schemas.py` — Strict Pydantic v2 request/response contracts with `extra="forbid"`.
- `src/token_studio/api/` — Async FastAPI app factory, observability middleware, domain error handler, REST routers, and static asset mounts.
- `src/token_studio/sdk/` — Typed sync (`TokenStudioClient`) and async (`AsyncTokenStudioClient`) `httpx` wrappers.
- `web/` + `index.html` — Offline-capable Precision Editorial Studio mirroring core math in client-side JS and upgrading automatically to live FastAPI when an API URL is connected.

## Single Source of Truth

Root `wcag_audit.py` contains zero duplicated math; it imports `main_legacy`, `audit_palette`, `contrast_ratio`, `grade_contrast`, and `rel_luminance` directly from `token_studio`.
