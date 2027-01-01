# Threat Model

## Scope & Assets

Stateless computational service performing color math, schema parsing, and code export with no database or user authentication secrets.

## Key Threats & Mitigations

1. **Algorithmic DoS via Deep Alias Cycles or Oversized Payloads:**
   - `parse_dtcg` tracks visited ancestor sets (`frozenset`) to stop cycles immediately in `O(V+E)`.
   - HTTP middleware rejects requests exceeding `8 MiB` (`Content-Length`) with `HTTP 413`.
2. **Malformed Color Strings / Injection in Exporters:**
   - Strict hex regex validation (`3-` or `6-digit` hex only) raises `InvalidColorError` before reaching CSS/XML/INI templates.
3. **Browser XSS in Offline Studio:**
   - Token values are normalized to `#rrggbb` and code outputs are written via `.textContent` instead of raw `innerHTML` for user-editable strings.
4. **Container Least Privilege:**
   - Multi-stage `Dockerfile` runs as non-root `studio` user with read-only source copy and explicit health check.
