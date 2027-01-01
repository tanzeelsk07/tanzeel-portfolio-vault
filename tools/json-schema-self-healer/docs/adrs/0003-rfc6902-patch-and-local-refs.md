# ADR 0003: RFC 6902 Audit Patches and Local-Only `$ref` Resolution

- **Status:** Accepted
- **Date:** 2026-10-08

## Context

Downstream pipelines need machine-readable diffs showing every semantic mutation applied to an LLM response. At the same time, allowing arbitrary remote `$ref` URLs in user-supplied JSON Schemas creates an SSRF vector and non-deterministic latency.

## Decision

1. Emit standard **RFC 6902 JSON Patch** operations (`add`, `remove`, `replace`) with RFC 6901 pointer escaping (`~0`, `~1`) alongside human-readable unified diffs.
2. Restrict `$ref` resolution strictly to **local document fragments** (`#` and `#/$defs/...`) with immutable cycle-detection state. Any external URI fails closed with `SchemaResolutionError` (HTTP `400`).

## Consequences

- **Positive:** Full determinism, zero SSRF exposure, exact round-trip patch verification under Hypothesis property tests.
- **Negative:** Schemas split across external HTTP URLs must be bundled prior to submission.
