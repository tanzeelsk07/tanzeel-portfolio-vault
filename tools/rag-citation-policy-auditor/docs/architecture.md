# Architecture Overview

`rag-citation-policy-auditor` separates text normalization, retrieval scoring, legal policy evaluation, storage, and presentation into isolated, strictly typed packages under `src/rag_auditor/`.

## Module Layout

- `multilingual/`: Unicode NFC cleanup, Devanagari digit folding, EN/HI/MR/Hinglish detection, abbreviation-safe claim splitting (`।`, `॥`, `.!?`), and cross-script concept canonicalization.
- `grounding/`: Inline citation extraction (`[1]`, `[doc:id]`, `Clause`, `Section`, `Article`, `धारा`, `खंड`, `कलम`), INR/lakhs/crores & date/entity extraction, BM25 Okapi + cosine + char 4-gram Jaccard + pluggable `DenseEmbedder`, and claim verdict synthesis.
- `policies/`: Strict Pydantic-validated YAML/JSON Policy DSL supporting `regex`, `contains_any`, `missing_disclaimer`, `pii_leak` (masked output), and `uncited_high_stakes`.
- `storage/`: Thread-safe SQLite WAL repository with versioned SQL migrations (`migrations/001_initial_schema.sql`, `002_analytics_views.sql`), idempotent upserts, and historical trend views.
- `reports/`: Markdown and strictly escaped standalone HTML compliance report renderers.
- `api/`: FastAPI OpenAPI 3.1 service on port `8003` with `X-Request-ID`, structured JSON logging, payload caps, and Prometheus `/metrics`.
- `sdk/`: Sync (`AuditorClient`) and async (`AsyncAuditorClient`) `httpx` clients.
- `web/` + `index.html`: Zero-dependency Precision Editorial viewer working in offline browser mode or against live FastAPI.

## Precedence Order for Claim Verdicts

1. `FABRICATED_CITATION`
2. `POLICY_BLOCK`
3. `CURRENCY_MISMATCH`
4. `DATE_MISMATCH`
5. `NUMERIC_MISMATCH`
6. `CONTRADICTION`
7. `EXCEPTION_MISSING`
8. `SUPPORTED`
9. `WEAK`
10. `UNSUPPORTED`
