# UE5 & UEFN GameDev QA Framework (`v3.0.0`)

Standalone performance telemetry, build-regression CI gating, UEFN 100K island auditing, and comment-aware static code-review rubric framework for Unreal Engine 5 (C++) and Fortnite Creative / UEFN (Verse).

[![CI](https://github.com/tanzeelsk07/ue5-gamedev-qa-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/tanzeelsk07/ue5-gamedev-qa-framework/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat-square)](./pyproject.toml)
[![Ruff](https://img.shields.io/badge/Code_Style-ruff-d7ff64?style=flat-square)](./ruff.toml)
[![mypy strict](https://img.shields.io/badge/Types-mypy_strict-2a6db0?style=flat-square)](./pyproject.toml)
[![Branch Coverage](https://img.shields.io/badge/Branch_Coverage-96.7%25-067647?style=flat-square)](./tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-067647?style=flat-square)](./LICENSE)
[![Scale Dataset v1.0.0](https://img.shields.io/badge/Release-Scale_Dataset_v1.0.0-6e40c9?style=flat-square)](https://github.com/tanzeelsk07/ue5-gamedev-qa-framework/releases/tag/v1.0.0)
[![Live Workbench](https://img.shields.io/badge/Live_Workbench-Open_App-0f62fe?style=flat-square)](https://tanzeelhussain.vercel.app/workbenches/ue5-qa)

## Capabilities
- **Unreal Insights Telemetry Analyzer (`src/ue5_qa/telemetry/analyzer.py`):** Parses CSV/JSON frame traces with header aliasing; computes average FPS, **1% low / 0.1% low FPS**, `p50`/`p95`/`p99` frame times, `GameThread`/`RenderThread`/`RHI`/`GPU`/`Mixed`/`Balanced` bottleneck classification, `16.67 ms` (60 FPS) & `8.33 ms` (120 FPS) budget breaches, and GC / PSO shader-compile / Niagara overdraw hitch spikes.
- **Build Regression CI Comparator (`src/ue5_qa/regression/comparator.py`):** Compares baseline vs candidate captures against configurable tolerances and returns `PASS`, `WARN`, or `FAIL` with explainable deltas.
- **UEFN 100K Island Memory & Spatial Audio Auditor (`src/ue5_qa/telemetry/uefn_audit.py`):** Audits memory-unit ceilings, per-client network kbps budgets, invalid attenuation radii (`inner >= outer`), and overlapping zone voice peaks.
- **Comment-Aware C++ & Verse Static Rubric Grader (`src/ue5_qa/rubric_grader/`):** Lexer-strips C++ (`//`, `/* */`), Verse (`#`, nested `<# #>`), and string literals before enforcing 8 rules covering GC raw pointers, unthrottled ticks, animation worker-thread races, unvalidated Server RPCs, synchronous asset stalls, unbounded Verse loops, unsafe option unwrapping, and non-atomic shop deductions.
- **Consolidated Reference Codebases:**
  - `ue5_plugin/CombatArchitecturePlugin/` — Unified UE5.4 plugin (`.uplugin`, `Build.cs`, 11 C++ gameplay/perf/net/anim/lighting modules, `EmberCurlNoise.hlsl`, scalability/Lumen/Nanite `.ini` configs, and evaluation review cases).
  - `uefn_verse/` — 10 Verse devices/helpers + `island-manifest.json`, `config/memory_budget.json`, and `config/audio_zones.json`.
  - Automated `pytest` scans every `.h`, `.cpp`, and `.verse` reference file through our own rubric grader (`100.0 / PASS`).
- **API, SDK, CLI & 4-Tab Workbench UI:** FastAPI service on port `8007` (`/health`, Prometheus `/metrics`, structured JSON logs), typed sync/async `httpx` SDK, `ue5-qa` CLI, and an offline-capable Precision Editorial HTML/CSS/JS workbench.

## Architecture

```mermaid
flowchart LR
  Trace[Unreal Insights CSV / JSON] --> Analyzer[telemetry.analyzer]
  Manifest[UEFN Memory & Audio Manifest] --> Uefn[telemetry.uefn_audit]
  Source[UE5 C++ / UEFN Verse] --> Grader[rubric_grader.grader]
  Analyzer --> CI[regression.comparator]
  Analyzer --> API[FastAPI :8007]
  CI --> API
  Uefn --> API
  Grader --> API
  API --> SDK[Python SDK / CLI]
  API --> UI[4-Tab Workbench UI]
```

## Quickstart

### Local Python
```bash
uv venv .venv && uv pip install --python .venv/bin/python -e ".[dev,load]"
.venv/bin/python scripts/build_sample_data.py
.venv/bin/python scripts/run_benchmark.py
.venv/bin/pytest --cov=src/ue5_qa --cov-branch --cov-fail-under=90 tests
.venv/bin/python -m ue5_qa.api.server
```
Open `http://127.0.0.1:8007/` (or open `index.html` directly for offline mode).

### Docker Compose
```bash
docker compose up --build -d
curl -s http://127.0.0.1:8007/health
```

### CLI
```bash
.venv/bin/ue5-qa analyze-trace data/hitchy_trace.json --build-id combat-soak
.venv/bin/ue5-qa compare data/baseline_trace.csv data/candidate_trace.csv
.venv/bin/ue5-qa audit-uefn data/uefn_island_sample.json
.venv/bin/ue5-qa grade uefn_verse/shop_transaction.verse
```

## Benchmark Summary (Measured)
- **Telemetry Throughput:** `99,539.3 frames/sec` (`2,180` frames); hitch detection `F1 = 1.0000`, bottleneck accuracy `1.0000`.
- **Static Rubric Grader (`n = 22` tricky corpus):** `Precision = 0.9091`, `Recall = 0.9091`, `F1 = 0.9091`, `FPR = 0.0909`, `p50 = 0.1427 ms`, `p95 = 0.3806 ms` (see [docs/benchmarks.md](docs/benchmarks.md) for documented multi-line macro and typedef limits).
- **Regression CI Gate (`n = 24` pairs):** `100%` true-positive regression catch (`12/12`), `0%` noisy-run false alarms (`0/12`).
- **Scale Artifacts (`scripts/build_scale_artifacts.py`):** `smoke` measured `70.38 MB` (`320K` Parquet + `210K` JSONL + DuckDB); `standard` planned `758.98 MB` (`4.2M` rows); `enterprise` planned `1,752.59 MB` (`10.5M` rows, `48.61h` @ 60 FPS).

## Documentation
- [Architecture & State Machines](docs/architecture.md)
- [Telemetry & UEFN Audit Guide](docs/telemetry.md)
- [Static Rubric Grader Rules](docs/rubric-grader.md)
- [UE5 & UEFN Consolidation Map](docs/ue5-uefn-consolidation.md)
- [API Reference](docs/api-reference.md) · [SDK & CLI Guide](docs/sdk-guide.md)
- [Benchmarks](docs/benchmarks.md) · [Operations Runbook](docs/operations-runbook.md) · [Threat Model](docs/threat-model.md)
- [ADRs](docs/adrs/0001-telemetry-percentiles-and-bottleneck-model.md)

## License
MIT © Shaikh Tanzeel Hussain
