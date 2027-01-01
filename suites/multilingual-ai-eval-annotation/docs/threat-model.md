# Threat Model

1. **Untrusted Code Execution:** Python sandbox runs with `python -I` (isolated mode), stripped environment, fresh temp working directory, strict wall-clock timeout, and 4,000-char stdout/stderr caps. Static analysis blocks `CRITICAL` findings (`eval`, `exec`, `shell=True`) before spawning subprocesses. Deployments evaluating hostile third-party code in production should add container/gVisor isolation.
2. **Oversized Request DoS:** Middleware rejects `Content-Length > 8 MiB` with `HTTP 413`.
3. **SQL Injection:** All SQLite operations use parameterized placeholders (`?`) and whitelisted dataset identifiers.
4. **Prompt Injection:** `inspect_prompt_guardrails` flags role overrides, secret exfiltration probes, delimiter escapes, and safety bypass cues.
5. **Container Least Privilege:** Multi-stage Docker image runs as non-root user `aieval`.
