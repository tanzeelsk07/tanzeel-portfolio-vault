# Shaikh Tanzeel Hussain — 17-Domain Engineering Portfolio & 7-Service Vault

[![Vercel Ready](https://img.shields.io/badge/Deploy-Vercel_Clean_URLs-0f62fe?style=flat-square)](./vercel.json)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat-square)](./Makefile)
[![License: MIT](https://img.shields.io/badge/License-MIT-067647?style=flat-square)](./LICENSE)

Precision Technical Editorial portfolio backed by **7 standalone, production-grade Python FastAPI platforms and consolidated suites** spanning **17 technical and domain tracks**, with offline-first interactive browser workbenches deployed via **Vercel**.

- **Candidate:** Shaikh Tanzeel Hussain · Delhi, India (Remote) · `shaikhtanzeel21@gmail.com` · English, Hindi & Marathi
- **Experience:** 36 months of AI training & software engineering across **Turing**, **iMerit**, **Scale AI**, **Surge AI**, and **Appen** (Dec 2023 – Nov 2026)

## 7 Production Platforms & Consolidated Suites

| Workbench Route | Project | Port | Clean Source | Branch Cov | Highlights |
|---|---|---:|---:|---:|---|
| `/workbenches/upi` | [`tools/upi-expense-reconciler`](./tools/upi-expense-reconciler/) | `8001` | `1.1106 MB` | `96.01%` | Multi-bank Indian UPI reconciliation, SQLite WAL + DuckDB, `7,614.8 rows/sec`, F1/MCC `1.0` |
| `/workbenches/json-healer` | [`tools/json-schema-self-healer`](./tools/json-schema-self-healer/) | `8002` | `1.0682 MB` | `94.24%` | Fault-tolerant LLM JSON lexer/parser, Draft 2020-12 healer, RFC 6902 patch emitter |
| `/workbenches/rag-auditor` | [`tools/rag-citation-policy-auditor`](./tools/rag-citation-policy-auditor/) | `8003` | `1.0462 MB` | `95.88%` | EN/HI/MR/Hinglish claim verifier + Consumer Rights, SaaS legal & AI grounding YAML packs |
| `/workbenches/wcag-studio` | [`tools/wcag-design-token-studio`](./tools/wcag-design-token-studio/) | `8004` | `1.1188 MB` | `96.03%` | WCAG 2.1, APCA Lc, OKLCH auto-remediation, CVD simulation, W3C DTCG exporters |
| `/workbenches/ai-eval` | [`suites/multilingual-ai-eval-annotation`](./suites/multilingual-ai-eval-annotation/) | `8005` | `1.1147 MB` | `93.45%` | RLHF Elo/Bradley-Terry, Cohen/Fleiss/Krippendorff IAA, AST coding grader, EN/HI/MR CMI |
| `/workbenches/ecom-ops` | [`suites/ecommerce-ops-marketing-analytics`](./suites/ecommerce-ops-marketing-analytics/) | `8006` | `1.1240 MB` | `95.33%` | Support intent/SLA predictor, Consumer Rights refunds, DuckDB warehouse, attribution & A/B/SRM |
| `/workbenches/ue5-qa` | [`suites/ue5-gamedev-qa-framework`](./suites/ue5-gamedev-qa-framework/) | `8007` | `1.0142 MB` | `96.70%` | Unreal Insights FPS/hitch analyzer, regression CI gate, UEFN 100K auditor, C++/Verse rubric grader & UE5.4 plugin |

Total clean tracked source across the repository: **`7.8975 MB`** (`806` files, zero fake bloat; all 7 projects pass the strict `1.0–5.0 MB` target). All generated scale datasets (`smoke` / `standard` / `enterprise`, multi-GB DuckDB/SQLite/Parquet/JSONL) live inside gitignored `artifacts/`.

## Vercel Deployment (Zero Backend Required)
- `vercel.json` enables `"cleanUrls": true`, `"trailingSlash": false`, security headers, immutable `/assets/*` caching, and clean `/workbenches/<slug>` rewrites.
- `scripts/build_vercel.mjs` builds a lean frontend-only `dist/` bundle (zero `.py`, tests, migrations, or `artifacts/`), rewriting relative `web/...` URLs inside `dist/` copies only so all 7 workbenches (including ES module apps) stay untouched as standalone products.
- `config.js` centralizes optional live FastAPI backend URLs (defaulting to offline browser mode when unset).

```bash
# Regenerate repo explorer snapshots & build Vercel dist/
python3 scripts/generate_catalog.py
node scripts/build_vercel.mjs

# Verify all 7 services + frontend links
python3 scripts/measure_codebase.py --strict
python3 tools/verify_vault.py

# Or launch all 7 FastAPI backends locally with Docker Compose
docker compose --profile tools --profile suites up --build -d
```

## Site Pages
- `/` — Precision Technical Editorial portfolio, 7 interactive workbenches, 17-domain traceability matrix, experience tabs, and credentials
- `/repo` — Offline-safe repository & source-code explorer across all 7 real repos (`data/projects/*.json`)
- `/resume` — Print-ready 3-page PDF resume
- `/404` — Custom error page
