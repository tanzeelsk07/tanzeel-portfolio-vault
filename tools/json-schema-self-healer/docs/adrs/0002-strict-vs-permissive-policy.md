# ADR 0002: Explicit `strict` vs `permissive` Healing Policies

- **Status:** Accepted
- **Date:** 2026-10-05

## Context

In high-assurance workflows (financial ledgers, safety gates, coding-AI grading rubrics), silently coercing `"CRITICAL"` from `"CRITCAL"` or dropping unexpected properties hides real model bugs. Conversely, in resilient agent tool-calling runtimes, minor type mismatches like `"42"` vs `42` can safely be normalized when logged with RFC 6902 audit patches.

## Decision

Default every API, CLI, and compatibility entrypoint to **`policy="strict"`**, which performs syntax recovery only and never mutates types, property names, enums, or defaults. Opt-in **`policy="permissive"`** unlocks schema-guided coercions, fuzzy enum recovery (`edit_distance / max_len <= 0.45`), typo key relocation, default injection, `uniqueItems` deduplication, and `additionalProperties: false` pruning.

## Consequences

- **Positive:** Preserves zero silent drift in strict grading pipelines (`schema_typo_and_coercion`: `0.0%` strict vs `62.5%` permissive), while boosting real-world tool-call recall from `85.83%` to `92.78%`.
- **Negative:** Callers expecting automatic coercion must explicitly pass `policy="permissive"`.
