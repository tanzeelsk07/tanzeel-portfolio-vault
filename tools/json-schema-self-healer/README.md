# json-schema-self-healer

**Deterministic, zero-LLM fault-tolerant JSON lexer, Draft 2020-12 schema healer, RFC 6902 patch emitter, and coding-AI tool-call evaluator.**

[![CI](https://github.com/tanzeelsk07/json-schema-self-healer/actions/workflows/ci.yml/badge.svg)](https://github.com/tanzeelsk07/json-schema-self-healer/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat-square)](./pyproject.toml)
[![Ruff](https://img.shields.io/badge/Code_Style-ruff-d7ff64?style=flat-square)](./ruff.toml)
[![mypy strict](https://img.shields.io/badge/Types-mypy_strict-2a6db0?style=flat-square)](./pyproject.toml)
[![Branch Coverage](https://img.shields.io/badge/Branch_Coverage-94.2%25-067647?style=flat-square)](./tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-067647?style=flat-square)](./LICENSE)
[![Scale Dataset v1.0.0](https://img.shields.io/badge/Release-Scale_Dataset_v1.0.0-6e40c9?style=flat-square)](https://github.com/tanzeelsk07/json-schema-self-healer/releases/tag/v1.0.0)
[![Live Workbench](https://img.shields.io/badge/Live_Workbench-Open_App-0f62fe?style=flat-square)](https://tanzeelhussain.vercel.app/workbenches/json-healer)

---

## Problem Statement

LLM agents, structured-output pipelines, and automated coding evaluators frequently emit nearly-valid JSON that breaks strict `json.loads()` or downstream tool-call validators:

- Markdown code fences (closed or unclosed) and conversational preambles/postscripts
- Python literals (`True`, `False`, `None`), JS `undefined`, `NaN`, and `Infinity`
- Single-quoted strings, typographic Unicode quotes (`‘’“”`), bare object keys, and `0x`/`0b`/`0o`/`1_024` numbers
- `//`, `/* */`, and `#` comments plus trailing commas
- Unescaped double quotes inside code-fix or SQL string literals
- Streaming truncation (`max_tokens` cutoffs leaving unclosed braces/brackets)
- Schema drift: key typos, minor enum misspellings, stringified integers/booleans, duplicate array items, and unexpected extra keys

Re-prompting an LLM for every syntax glitch wastes latency and tokens. Conversely, aggressive regex hacks silently corrupt valid payloads or hallucinate data from unrecoverable refusals. `json-schema-self-healer` provides a **deterministic, auditable compiler pipeline** that repairs recoverable failures in ~1.9–2.2 ms while conservatively rejecting unrecoverable inputs (`0` false-positive heals in benchmark testing).

---

## Architecture

```mermaid
flowchart LR
    Raw["Raw LLM Output"] --> Lexer["Fault-Tolerant Lexer\n(fences, quotes, comments, literals, hex)"]
    Lexer --> Parser["Recursive-Descent Parser\n(missing/trailing commas, bare keys, EOF close)"]
    Parser -->|"Unrecoverable\n(PROSE_NO_JSON / DANGLING_KEY / DEPTH)"| Reject["Structured Diagnostic\n(confidence = 0.0, ok = false)"]
    Parser --> Healer["Policy-Aware Schema Healer\n(strict = no-op | permissive = coerce, typo, enum, $ref)"]
    Healer --> Validator["Draft 2020-12 Validator\n($defs/$ref, allOf/anyOf/oneOf/not, if/then/else, formats)"]
    Validator --> Patch["RFC 6902 Patch & Unified Diff\n+ Weighted Confidence Trace"]
    Patch --> Out["HealResponse JSON\n(CLI · FastAPI · SDK · Workbench)"]
```

- **Single Source of Truth:** All logic lives in `src/json_healer/`. Root `healer.py` is a thin compatibility wrapper re-exporting `json_healer.cli:main` and `json_healer.compat:*`.
- **Two Explicit Policies:**
  - `strict` (default): syntax-only recovery; never alters types, keys, enums, or defaults.
  - `permissive`: enables Draft 2020-12-guided type coercion, edit-distance enum recovery (`<= 0.45`), typo key relocation, missing required default injection, `uniqueItems` deduplication, and `additionalProperties: false` pruning.
- **Coding-AI Tool-Call Evaluator (`coding_eval/`):** Scores multi-candidate LLM outputs with the unbiased Codex `pass@k` estimator across built-in presets (`defect_report`, `sql_query_call`, `cpp_patch_envelope`, `python_eval_result`).

---

## Reproducible Adversarial Benchmark (v3.0.0)

Measured via `python scripts/run_benchmark.py` against `data/adversarial_benchmark.json` (**1,440 cases**: 120 cases × 12 taxonomies, seed `202603`, including hard ambiguous edge cases and 3 unrecoverable classes).

### Aggregate Metrics

| Policy | Total Cases | Recoverable Recall | Unrecoverable Rejection | Precision | F1 | False-Positive Heals | p50 Latency | p95 Latency | Throughput | Peak RAM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `strict` | 1,440 | **85.46%** (923/1,080) | **100.00%** (360/360) | **100.00%** | **0.9216** | **0** | 1.87 ms | 2.39 ms | 528.6 req/s | 0.15 MB |
| `permissive` | 1,440 | **92.69%** (1,001/1,080) | **100.00%** (360/360) | **100.00%** | **0.9620** | **0** | 2.22 ms | 3.74 ms | 414.1 req/s | 0.15 MB |

### Per-Taxonomy Breakdown (`n = 120` per class)

| Taxonomy | Expected | Raw `json.loads` | `strict` Healed | `permissive` Healed | Notes on Non-100% Cases |
|---|---|---:|---:|---:|---|
| `markdown_fence` | Recoverable | 0.0% | 100.0% | 100.0% | Closed & unclosed fenced blocks + missing brace |
| `prose_wrapper` | Recoverable | 0.0% | 90.8% | 90.8% | Decoy `{2.1}` brace inside prose preamble trips first-brace slice |
| `python_literals` | Recoverable | 0.0% | 91.7% | 91.7% | `NaN` maps safely to `null`, rejected by integer schema (no invented value) |
| `comments_and_trailing_commas` | Recoverable | 0.0% | 100.0% | 100.0% | `//`, `/* */`, `#` comments + trailing commas |
| `single_and_smart_quotes` | Recoverable | 0.0% | 100.0% | 100.0% | Single quotes, apostrophes, Unicode curly quotes |
| `bare_keys_and_hex` | Recoverable | 0.0% | 100.0% | 100.0% | Unquoted keys + `0x`, `+N`, `1_024` literals |
| `unescaped_inner_quote` | Recoverable | 0.0% | 86.7% | 86.7% | Multi-quote code calls like `printf("x=%d", v)` remain ambiguous |
| `truncated_closing_brace` | Recoverable | 0.0% | 100.0% | 100.0% | Unclosed fence + container closing stack |
| `schema_typo_and_coercion` | Recoverable | 0.0% | 0.0% | 65.0% | Strict refuses drift; permissive rejects `"URGNT_P0"` & `"LWO"` (dist 2/3 > 0.45) |
| `prose_no_json` | Unrecoverable | 0.0% | 0.0% | 0.0% | 100% correctly abstained (`PROSE_NO_JSON`) |
| `severe_mid_key_truncation` | Unrecoverable | 0.0% | 0.0% | 0.0% | 100% correctly abstained (`DANGLING_KEY`) |
| `semantic_schema_conflict` | Unrecoverable | 0.0% | 0.0% | 0.0% | 100% correctly rejected (`schema_invalid`) |

### Coding-AI Tool-Call `pass@k` Lift (`n = 384` multi-preset samples)

| Metric | Raw (`json.loads`) | Healed (`permissive`) | Lift |
|---|---:|---:|---:|
| `pass@1` | 15.62% | **67.88%** | **+52.26 pp** |
| `pass@3` | 46.88% | **86.46%** | **+39.58 pp** |

---

## Multi-Tier Scale Dataset Profiles

`scripts/build_scale_artifacts.py` deterministically generates sharded adversarial JSONL corpora into gitignored `artifacts/` across 3 profiles:

| Profile | Total Payloads | Shards | Taxonomies | Target / Measured Size | Command |
|---|---:|---:|---:|---:|---|
| `smoke` | 55,000 | 2 | 12 | ~60–75 MB (verified end-to-end) | `python scripts/build_scale_artifacts.py --profile smoke` |
| `standard` | 520,000 | 8 | 12 | ~605–660 MB (`--plan-only` verified) | `python scripts/build_scale_artifacts.py --profile standard` |
| `enterprise` | 1,100,000 | 16 | 12 | ~1.25–1.40 GB (`--plan-only` verified) | `python scripts/build_scale_artifacts.py --profile enterprise` |

---

## Quickstart

### 1. Local Install & Verification

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,load]"
make lint typecheck test bench
```

### 2. CLI Usage

```bash
# Legacy flags (backward compatible)
python healer.py --input payload.txt --preset defect_report --show-diff

# Subcommands (v3)
.venv/bin/json-heal heal payload.txt --preset defect_report --policy permissive
.venv/bin/json-heal heal payload.txt --preset defect_report --patch-only
.venv/bin/json-heal batch data/batch_smoke.jsonl --preset defect_report
.venv/bin/json-heal eval data/coding_eval_samples.json --k 1,3
.venv/bin/json-heal openapi --output openapi/openapi.json
.venv/bin/json-heal serve --host 0.0.0.0 --port 8002
```

### 3. Python SDK (Sync & Async)

```python
from json_healer.sdk import HealerClient
from json_healer.schemas import HealingPolicy

with HealerClient(base_url="http://127.0.0.1:8002") as client:
    res = client.heal(
        raw="```json\n{tool: 'scan_sql_nulls', severity: 'CRITCAL', line: '42', fix: 'Bind param'}\n```",
        policy=HealingPolicy.PERMISSIVE,
    )
    assert res.ok
    print(res.parsed, res.patch)
```

### 4. Interactive Workbench & Docker

```bash
docker compose up --build -d
# Workbench UI: http://127.0.0.1:8002/
# OpenAPI Docs: http://127.0.0.1:8002/docs
# Health Probe: http://127.0.0.1:8002/health
# Prometheus:   http://127.0.0.1:8002/metrics
```

The Precision Editorial UI (`index.html` + `web/`) runs in **Offline Browser Engine** mode directly in any browser with no server required, or switches cleanly to **Live FastAPI Service** mode against any reachable API base URL.

---

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness & readiness status with preset/taxonomy counts |
| `GET` | `/metrics` | Prometheus OpenMetrics scrape endpoint |
| `POST` | `/v1/heal` | Heal & validate a single malformed LLM JSON payload |
| `POST` | `/v1/heal/batch` | Repair up to 5,000 payloads in one request |
| `POST` | `/v1/validate` | Draft 2020-12 schema validation without mutation |
| `POST` | `/v1/eval/coding` | Unbiased `pass@k` coding-AI tool-call evaluation |
| `GET` | `/v1/presets` | List built-in Draft 2020-12 schema presets |
| `GET` | `/v1/presets/{name}` | Fetch one preset schema by key |
| `GET` | `/v1/taxonomies` | Enumerate the 12 adversarial corruption taxonomies |

Full machine-readable contract: [`openapi/openapi.json`](openapi/openapi.json) and JSON Schemas under [`schemas/`](schemas/).

---

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — Pipeline internals & data flow
- [`docs/failure-taxonomies.md`](docs/failure-taxonomies.md) — All 12 taxonomies & conservative rejection boundaries
- [`docs/api-reference.md`](docs/api-reference.md) — Endpoint contracts, error codes, and payload caps
- [`docs/sdk-guide.md`](docs/sdk-guide.md) — Sync & async `httpx` client usage
- [`docs/benchmarks.md`](docs/benchmarks.md) — Methodology, latency profile, and reproduction steps
- [`docs/operations-runbook.md`](docs/operations-runbook.md) — Deployment, Kubernetes/Helm, Prometheus alerts, and troubleshooting
- [`docs/threat-model.md`](docs/threat-model.md) — DoS limits, external `$ref` SSRF block, and non-root container hardening
- Architecture Decision Records: [`docs/adrs/`](docs/adrs/)

---

## License

MIT — see [`LICENSE`](LICENSE).
