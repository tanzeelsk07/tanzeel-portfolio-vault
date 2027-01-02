# rag-citation-policy-auditor

**Multilingual (English, Hindi, Marathi, Hinglish) RAG citation grounding engine, Legal & Consumer Rights Policy DSL, and SQLite WAL compliance audit platform.**

[![CI](https://github.com/tanzeelsk07/rag-citation-policy-auditor/actions/workflows/ci.yml/badge.svg)](https://github.com/tanzeelsk07/rag-citation-policy-auditor/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat-square)](./pyproject.toml)
[![Ruff](https://img.shields.io/badge/Code_Style-ruff-d7ff64?style=flat-square)](./ruff.toml)
[![mypy strict](https://img.shields.io/badge/Types-mypy_strict-2a6db0?style=flat-square)](./pyproject.toml)
[![Branch Coverage](https://img.shields.io/badge/Branch_Coverage-95.9%25-067647?style=flat-square)](./tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-067647?style=flat-square)](./LICENSE)
[![Scale Dataset v1.0.0](https://img.shields.io/badge/Release-Scale_Dataset_v1.0.0-6e40c9?style=flat-square)](https://github.com/tanzeelsk07/rag-citation-policy-auditor/releases/tag/v1.0.0)
[![Live Workbench](https://img.shields.io/badge/Live_Workbench-Open_App-0f62fe?style=flat-square)](https://tanzeelhussain.vercel.app/workbenches/rag-auditor)

---

## Problem Statement

Enterprise RAG assistants operating across Indian consumer e-commerce, commercial SaaS contracts, and regulated support desks routinely produce subtle, high-liability errors:

- **Numeric, Currency & Date Drift:** Claiming `"₹25,000"` or `"24 hours"` when the policy states `"₹5,000"` or `"7 business days"`, or misreading Indian numbering (`lakhs`, `crores`, `लाख`, `करोड`).
- **Fabricated Citations:** Inventing nonexistent `[doc:ghost-statute-2099]` or `Section 99(4)` references.
- **Omitted Caveats & Polarity Flips:** Using absolute wording (`"guaranteed instant refund"`) when clauses carry pending bank-reconciliation or inspection exceptions.
- **Legal & Dark-Pattern Non-Compliance:** Drip pricing, false urgency, basket sneaking, forced continuity, uncapped indemnity, silent auto-renewal, or leaked PAN/Aadhaar/API keys.
- **Multilingual Blind Spots:** Naive ASCII regexes fail on Devanagari purna viram (`।`), Devanagari digits (`०-९`), Marathi morphology (e.g., `हमीपत्र` ≠ `हमी`), and code-mixed Hinglish.

`rag-citation-policy-auditor` solves these deterministically with zero external LLM calls, producing span-level verdicts, masked policy violation records, SQLite WAL audit trails, and downloadable JSON/Markdown/HTML compliance reports.

---

## Architecture

```mermaid
flowchart LR
    In["Source Clauses + RAG Answer\n(EN / HI / MR / Hinglish)"] --> Norm["Unicode NFC & Digit Fold\n+ Script/Lexical Detector"]
    Norm --> Split["Atomic Claim Splitter\n(। / .!? / Legal Abbrev Guards)"]
    Split --> Policy["YAML/JSON Policy DSL Engine\n(Consumer Rights · SaaS Legal · AI Safety)"]
    Split --> Ground["Hybrid Grounding Verifier\n(BM25 · Cosine · Char n-Gram · Embedder)"]
    Ground --> Cite["Citation & Entity Checks\n(₹/lakhs/crores · Dates · PAN/GSTIN · Contradiction)"]
    Policy --> Agg["Compliance Aggregator\n(PASS / WARN / BLOCK + PII Masking)"]
    Cite --> Agg
    Agg --> DB[("SQLite WAL Store\n& Trend Views")]
    Agg --> Out["FastAPI :8003 · SDK · CLI\n· Offline/Live Audit Viewer"]
```

- **Single Source of Truth:** Root `auditor.py` is a thin wrapper delegating strictly to `src/rag_auditor/`.
- **3 Built-In Policy Packs (`policies/`, 17 rules total):**
  1. `indian_consumer_rights.yaml` (7 rules): false urgency, drip pricing, forced continuity, basket sneaking, absolute instant refunds, no-return waivers, grievance officer SLA hints.
  2. `commercial_saas_legal.yaml` (6 rules): uncapped indemnity, silent auto-renewal, unilateral terms/sole arbitrator, masked PII/PAN/API-key leakage, asymmetric IP assignment, cure-period notice.
  3. `enterprise_ai_grounding.yaml` (4 rules): missing professional disclaimer, prompt-injection override signals, credential exposure, uncited statutory assertions.

---

## Reproducible Multilingual Benchmark (v3.0.0)

Measured via `python scripts/run_benchmark.py` against `data/multilingual_benchmark.json` (**480 cases**: 4 languages × 10 scenarios × 12 cases, seed `202604`, including hard lexical paraphrases with no neural embeddings).

### Per-Language Results (`n = 120` each)

| Language | TP | FP | FN | TN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **English (`en`)** | 96 | 3 | 0 | 21 | **0.9697** | **1.0000** | **0.9846** | 12.50% |
| **Hindi (`hi`)** | 96 | 1 | 0 | 23 | **0.9897** | **1.0000** | **0.9948** | 4.17% |
| **Marathi (`mr`)** | 96 | 3 | 0 | 21 | **0.9697** | **1.0000** | **0.9846** | 12.50% |
| **Hinglish (`hinglish`)** | 96 | 4 | 0 | 20 | **0.9600** | **1.0000** | **0.9796** | 16.67% |
| **Overall (`n = 480`)** | **384** | **11** | **0** | **85** | **0.9722** | **1.0000** | **0.9859** | **11.46%** |

- **Latency & Footprint:** `p50 = 13.70 ms` · `p95 = 17.13 ms` · `p99 = 18.59 ms` · **74.6 req/s** · Peak RAM **0.29 MB**.
- **Documented Failure Cause:** All 11 false positives occur on `grounded_paraphrase` (**77.08%** scenario accuracy, 37/48), where heavily paraphrased claims share minimal lexical/4-gram overlap with the source clause without a neural multilingual dense encoder. All 9 remaining scenarios (`grounded_exact`, `numeric_drift`, `currency_drift`, `date_drift`, `exception_missing`, `fabricated_citation`, `policy_block_dark_pattern`, `policy_block_saas_legal`, `unsupported_hallucination`) achieved **100.0%**. The `DenseEmbedder` protocol in `src/rag_auditor/grounding/scorers.py` supports plugging in external neural embeddings when lower paraphrase FPR is required.

---

## Multi-Tier Scale Profiles (`scripts/build_scale_artifacts.py`)

Deterministic sharded JSONL + SQLite WAL index + Snappy Parquet index stored under gitignored `artifacts/`:

| Profile | Total Cases | Shards | Output Format | Size |
|---|---:|---:|---|---|
| `smoke` | 30,000 | 2 | JSONL + SQLite WAL + Snappy Parquet | Verified end-to-end (~55–75 MB) |
| `standard` | 320,000 | 8 | JSONL + SQLite WAL + Snappy Parquet | `--plan-only` verified (~740–810 MB) |
| `enterprise` | 600,000 | 16 | JSONL + SQLite WAL + Snappy Parquet | `--plan-only` verified (~1.45–1.55 GB) |

---

## Quickstart

### Local Install & Tests
```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,scale,load]"
make lint typecheck test bench
```

### CLI Usage
```bash
# Legacy flags (backward compatible)
python auditor.py --source policy.txt --answer draft.txt --format md

# v3 Subcommands
.venv/bin/rag-audit audit --source policy.txt --answer draft.txt \
  --policies enterprise_ai_grounding,indian_consumer_rights --persist --format html
.venv/bin/rag-audit policies
.venv/bin/rag-audit history --language hi --limit 20
.venv/bin/rag-audit trends --days 30
.venv/bin/rag-audit openapi --output openapi/openapi.json
.venv/bin/rag-audit serve --host 0.0.0.0 --port 8003
```

### Python SDK
```python
from rag_auditor.schemas import AuditRequest
from rag_auditor.sdk import AuditorClient

with AuditorClient(base_url="http://127.0.0.1:8003") as client:
    res = client.audit(
        AuditRequest(
            source_text="Clause 4.2: Refunds up to ₹5,000 are reviewed after inspection.",
            answer_text="Extra convenience fee added at final step. Refund is ₹25,000.",
            policy_packs=["enterprise_ai_grounding", "indian_consumer_rights"],
        )
    )
    print(res.summary.compliance_status, len(res.policy_violations))
```

### Docker Compose & Audit Viewer UI
```bash
docker compose up --build -d
# Audit Viewer UI: http://127.0.0.1:8003/
# OpenAPI Docs:    http://127.0.0.1:8003/docs
# Health Probe:    http://127.0.0.1:8003/health
# Prometheus:      http://127.0.0.1:8003/metrics
```

---

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — Pipeline layers & SQLite schema
- [`docs/multilingual-pipeline.md`](docs/multilingual-pipeline.md) — Devanagari, Marathi morphology & Hinglish handling
- [`docs/policy-dsl.md`](docs/policy-dsl.md) — Authoring custom YAML/JSON policy packs
- [`docs/api-reference.md`](docs/api-reference.md) — REST endpoints & OpenAPI 3.1 contract
- [`docs/sdk-guide.md`](docs/sdk-guide.md) — Sync & async `httpx` client examples
- [`docs/benchmarks.md`](docs/benchmarks.md) — Per-language evaluation & failure analysis
- [`docs/operations-runbook.md`](docs/operations-runbook.md) — Deployment, K8s/Helm, alerts & Locust load testing
- [`docs/threat-model.md`](docs/threat-model.md) — PII redaction, SQL safety & container hardening
- Architecture Decision Records: [`docs/adrs/`](docs/adrs/)

## License

MIT — see [`LICENSE`](LICENSE).
