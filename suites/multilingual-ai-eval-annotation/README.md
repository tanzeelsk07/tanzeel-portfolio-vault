# Multilingual AI Eval & Annotation Suite

Production RLHF evaluation platform, pure-Python Inter-Annotator Agreement (IAA) engine, AST + sandboxed Coding-AI submission grader, English/Hindi/Marathi multilingual NLP toolkit, and SQLite WAL annotation warehouse.

[![CI](https://github.com/tanzeelsk07/multilingual-ai-eval-annotation/actions/workflows/ci.yml/badge.svg)](https://github.com/tanzeelsk07/multilingual-ai-eval-annotation/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat-square)](./pyproject.toml)
[![Ruff](https://img.shields.io/badge/Code_Style-ruff-d7ff64?style=flat-square)](./ruff.toml)
[![mypy strict](https://img.shields.io/badge/Types-mypy_strict-2a6db0?style=flat-square)](./pyproject.toml)
[![Branch Coverage](https://img.shields.io/badge/Branch_Coverage-93.5%25-067647?style=flat-square)](./tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-067647?style=flat-square)](./LICENSE)
[![Scale Dataset v1.0.0](https://img.shields.io/badge/Release-Scale_Dataset_v1.0.0-6e40c9?style=flat-square)](https://github.com/tanzeelsk07/multilingual-ai-eval-annotation/releases/tag/v1.0.0)
[![Live Workbench](https://img.shields.io/badge/Live_Workbench-Open_App-0f62fe?style=flat-square)](https://tanzeelhussain.vercel.app/workbenches/ai-eval)

## Capabilities

- **RLHF Rubrics, Elo & Bradley-Terry MLE (`annotation/`):** Weighted multi-criteria scoring with hard-fail safety gates, speeding detection, exact zero-sum Elo updates, and Bradley-Terry maximum-likelihood ranking with Fisher 95% confidence intervals.
- **Pure-Python IAA Engine (`annotation/iaa.py`):** Computes pairwise-mean **Cohen's Kappa**, **Fleiss' Kappa**, and **Krippendorff's Alpha** (both `nominal` and `ordinal` distance functions) with missing-value support.
- **Consensus Adjudication & Drift (`annotation/adjudication.py`):** Majority/trust-weighted voting, tie escalation, golden-question calibration, accuracy-drift and speeding alerts, plus full confusion-matrix metrics (`accuracy`, `precision`, `recall`, `F1`, `balanced_accuracy`, `MCC`).
- **Coding-AI Submission Grader (`coding_grader/`):** Python `ast` static analyzer (cyclomatic complexity, mutable default args, bare `except`, dangerous `eval`/`exec`/`subprocess(..., shell=True)`, disallowed imports), static rubric checks for SQL/JS/C++, hallucinated API registry (UE5 + Python stdlib), isolated subprocess unit-test runner with wall-clock timeout and output caps, and exact unbiased `pass@k`.
- **EN / HI / MR Multilingual NLP (`multilingual/`):** Idempotent Unicode NFC normalization, Devanagari digit folding (`०–९ → 0–9`), zero-width character stripping, script-ratio & Gambäck–Das **Code-Mixing Index (CMI)**, Marathi/Hindi/Hinglish/MR-EN classification, transliteration consistency checks, numeric/negation parity verification, and BPE-density estimates.
- **Consolidated Pipelines (`pipelines/`):** Multi-stage code-review trace, strict JSON tool-payload validator, clause-grounding verifier, 40-case regression matrix, prompt-injection guardrail scanner, compiler-error repair trace, memory-tier descriptor, and LLM batch token-cost estimator.
- **SQLite WAL Store (`storage/`, `migrations/`):** Versioned SQL schema with analytical views (`v_annotator_health`, `v_pairwise_counts`) and JSONL/CSV RLHF dataset exporters.
- **FastAPI Service (:8005), Typed SDK, CLI & Browser Workbench:** Offline-ready 4-tab Precision Editorial Workbench upgrading seamlessly to live FastAPI.

## Architecture

```mermaid
flowchart LR
  UI["4-Tab Browser Workbench (Offline + Live :8005)"] --> API["FastAPI Service (:8005) / CLI / httpx SDK"]
  API --> ANN["RLHF Rubrics · Elo · Bradley-Terry · IAA · Drift"]
  API --> CODE["Coding-AI Grader (AST · API Scan · Sandbox)"]
  API --> ML["EN / HI / MR NLP (NFC · CMI · Parity)"]
  API --> PIPE["Eval Pipelines (Guardrails · Budget · Matrix)"]
  ANN & CODE & ML --> DB[("SQLite WAL Store + Analytical Views")]
  DB --> EXP["JSONL / CSV RLHF Export"]
  API --> OBS["Prometheus /metrics + Structured JSON Logs"]
```

## Quickstart

```bash
pip install -e ".[dev,scale]"

# Run CLI subcommands
ai-eval-suite iaa --matrix data/iaa_cohorts_and_drift.json --mode ordinal
ai-eval-suite leaderboard --votes data/pairwise_rlhf_votes.json
ai-eval-suite multilingual --source "Why did my refund show pending after 5 days?" --target "५ दिनों के बाद मेरा रिफंड लंबित क्यों है?"
ai-eval-suite budget --cases 1000 --in-tok 800 --out-tok 400 --price-in 3 --price-out 15 --cache-hit 0.5

# Start FastAPI server + browser workbench on http://127.0.0.1:8005
ai-eval-suite serve --host 127.0.0.1 --port 8005
```

Or run with Docker Compose:

```bash
docker compose up --build
```

## Reproducible 3-Pillar Benchmarks

Executed via `python scripts/run_benchmark.py` (`data/` = `856.2 KiB`, `seed=202706`, peak RSS **`33.55 MB`**):

### Pillar 1 — IAA Cohorts, Annotator Drift & RLHF Leaderboard (`n = 3,300` votes)

| Cohort | Cohen's κ (Mean) | Fleiss' κ | Krippendorff's α (Ordinal) | Interpretation |
| --- | ---: | ---: | ---: | --- |
| `high_agreement` | 0.8067 | 0.8065 | 0.9481 | `almost_perfect` |
| `moderate_agreement` | 0.4523 | 0.4491 | 0.3034 | `fair` |
| `noisy_random` | 0.0431 | 0.0378 | 0.0053 | `poor_retrain_required` |

- **Drift Detection:** `P = 1.0`, `R = 1.0`, `F1 = 1.0`, `MCC = 1.0` (6 annotators, 2 drifted/speeding flagged).
- **Leaderboard Top Model:** `model-delta-72b` (`BT = 1052.61 [1033.22, 1072.00]`, `Elo = 1078.33`, `win_rate = 59.88%` across `1,701` matches; Pillar 1 total elapsed `30.27 ms`).

### Pillar 2 — Coding-AI Grader (`n = 40`, isolated subprocess sandbox enabled)

- **Metrics:** `accuracy = 1.0`, `precision = 1.0`, `recall = 1.0`, `F1 = 1.0`, `timeouts_caught = 5`
- **Sample `pass@k`:** `pass@1 = 0.125`, `pass@3 = 0.3376`
- **Latency:** `p50 = 25.025 ms`, `p95 = 352.7553 ms` (dominated by `0.35s` infinite-loop timeout guard)

### Pillar 3 — Multilingual EN / HI / MR / Code-Mixed Parity (`n = 240` pairs)

- **Metrics:** `accuracy = 0.8333`, `precision = 1.0`, `recall = 0.75`, `F1 = 0.8571`, `MCC = 0.7071`
- **Avg CMI:** `source = 0.0`, `target = 5.83` (reflects technical Latin loanwords inside Devanagari targets)
- **Latency:** `p50 = 0.4837 ms`, `p95 = 0.5853 ms`
- **Documented Edge Case:** Code-mixed Hinglish sample (`"Mera refund 5 din se pending hai"` vs `"Mera rifand 5 din se pending nahi hai"`) is intentionally flagged as a negation flip, illustrating why naive lexical matching misses transliterated polarity changes.

## Multi-Tier Scale Artifacts (`artifacts/`)

| Profile | Rows | JSONL | Parquet | SQLite | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| `smoke` (verified on disk) | 140,000 | 51.25 MB | 0.97 MB | 14.61 MB | **66.82 MB** |
| `standard` (`--plan-only`) | 1,850,000 | ~677.49 MB | ~14.11 MB | ~194.07 MB | **~885.68 MB** |
| `enterprise` (`--plan-only`) | 4,000,000 | ~1,464.84 MB | ~30.52 MB | ~419.62 MB | **~1,914.98 MB** |

## Documentation

- [Architecture](docs/architecture.md) · [IAA & RLHF Math](docs/iaa-and-rlhf.md) · [Coding Grader](docs/coding-grader.md) · [Multilingual NLP](docs/multilingual-nlp.md)
- [API Reference](docs/api-reference.md) · [SDK Guide](docs/sdk-guide.md) · [Benchmarks](docs/benchmarks.md) · [Operations Runbook](docs/operations-runbook.md) · [Threat Model](docs/threat-model.md)
- ADRs: [0001 Bradley-Terry MM Solver](docs/adrs/0001-bradley-terry-mm-solver.md), [0002 Krippendorff Ordinal Alpha](docs/adrs/0002-krippendorff-ordinal-alpha.md), [0003 Isolated Python Sandbox](docs/adrs/0003-isolated-python-sandbox.md)

## License

MIT License — see `LICENSE`.
