# Policy DSL Reference

Policy packs are YAML or JSON documents loaded from `policies/` (or validated via `POST /v1/policies/validate`).

## Supported Predicates

| Predicate | Required Fields | Behavior |
|---|---|---|
| `regex` | `patterns` | Emits one violation per regex match with exact character spans |
| `contains_any` | `keywords` | Emits a violation on first case-insensitive keyword hit |
| `missing_disclaimer` | `keywords`, `disclaimer_keywords` | Fires only if a trigger phrase appears and none of the disclaimers exist |
| `pii_leak` | *(none)* | Scans for PAN, Aadhaar-like 12-digit IDs, API keys, and Bearer tokens (always masked in output) |
| `uncited_high_stakes` | `keywords` | Flags claims containing high-stakes terms with zero inline citations |

## Severity Tiers
- `BLOCK`: sets run `compliance_status = "BLOCK"` and marks matched claims `POLICY_BLOCK`.
- `WARN`: sets run `compliance_status = "WARN"` (unless a `BLOCK` also exists).
- `INFO`: recorded in `policy_violations` for hygiene review without failing compliance.
