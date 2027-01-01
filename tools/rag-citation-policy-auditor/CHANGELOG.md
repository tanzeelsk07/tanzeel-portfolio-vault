# Changelog

## [3.0.0] - 2026-10-15

### Added
- **Multilingual NLP Layer (`multilingual/`):** Unicode NFC normalization, Devanagari digit folding (`०-९` → `0-9`), script/lexical language detection (`en`, `hi`, `mr`, `hinglish`), purna viram (`।`, `॥`) + legal-abbreviation atomic claim splitter, and cross-script concept canonicalization.
- **Hybrid Grounding Engine (`grounding/`):** Span-level citation extractor & fabricated-citation checker, INR/lakhs/crores currency & date/entity parser (`PAN`, `GSTIN`, regulators), BM25 Okapi + cosine + char 4-gram Jaccard + pluggable `DenseEmbedder`, contradiction detector with Marathi `हमीपत्र` guard and caveat handling.
- **Legal & Consumer Rights Policy DSL (`policies/`):** Configurable YAML/JSON engine with severity tiers (`BLOCK`, `WARN`, `INFO`), PII masking, and 3 built-in packs (17 rules total).
- **SQLite WAL Audit Store (`storage/`, `migrations/`):** Versioned SQL migrations, idempotent audit run persistence, filtered history, and daily compliance trend views.
- **FastAPI API, SDK & CLI:** OpenAPI 3.1 service on port `8003`, `/health`, `/metrics`, JSON/MD/HTML report export, typed sync/async `httpx` SDK, and v3 CLI subcommands.
- **Precision Audit Viewer UI (`index.html`, `web/`):** Light/dark workbench with inline color-coded claim highlighting, multilingual presets, policy rule inspector, and downloadable JSON/HTML reports.
- **Scale, Benchmarks & DevOps:** Per-language benchmark (`n=480`), 3-profile scale builder (JSONL + SQLite + Snappy Parquet), Hypothesis Unicode fuzzing (`>=90%` branch coverage), Locust load script, Dockerfile, K8s/Helm, Prometheus/Grafana, and CI workflow.
