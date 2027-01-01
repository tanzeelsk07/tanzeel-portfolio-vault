# ADR 0002: YAML/JSON Policy DSL with Masked PII Violations

- **Status:** Accepted
- **Date:** 2026-10-06

## Decision
Externalize legal, consumer-rights, and AI safety rules into declarative YAML/JSON packs validated via Pydantic v2 (`extra="forbid"`), and mask sensitive regex matches (`PAN`, `Aadhaar`, `sk-*`, `Bearer`) before persisting to SQLite or returning HTTP responses.

## Consequences
Legal teams can review and version compliance packs without touching Python code, and audit tables never become a secondary secret leak store.
