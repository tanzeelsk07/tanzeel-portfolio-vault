# Threat Model & Hardening

## Trust Boundaries
- **Untrusted Trace Uploads:** CSV/JSON frame traces may contain malformed numbers, extreme values, or oversized payloads. Pydantic v2 enforces numeric bounds (`frame_time_ms <= 1000.0`, `frame_index >= 0`), and row-level parse failures are quarantined into `parse_warnings[]`.
- **Untrusted Source Code in Rubric Grader:** Source text is NEVER compiled, executed, or passed to a shell subprocess. All C++ and Verse analysis is strictly linear-time lexical stripping + regex evaluation.
- **Container & Runtime Hardening:** Multi-stage Docker build drops build tooling, executes as non-root user `app`, sets `no-new-privileges:true`, and exposes stateless endpoints only.
- **Scale Storage Isolation:** Large generated DuckDB/Parquet/JSONL datasets remain inside gitignored `artifacts/` so oversized binaries are never committed.
