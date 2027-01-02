# Reproducible Benchmarks

Generated via `.venv/bin/python scripts/run_benchmark.py` (results persisted in `data/benchmark_results.json`).

## Pillar 1 — Unreal Insights Telemetry & Hitch Detection
| Metric | Value |
|---|---|
| Frames processed | `2,180` |
| Throughput | `99,539.3 frames/sec` |
| Bottleneck classification accuracy (`GT`/`RT`/`RHI`/`GPU`/`Mixed`) | `1.0000` |
| Hitch detection Precision / Recall / F1 | `1.0000 / 1.0000 / 1.0000` (`TP=17, FP=0, FN=0`) |

## Pillar 2 — UE5 C++ & UEFN Verse Static Rubric Grader
Evaluated against `data/rubric_corpus.json` (22 curated snippets spanning clean patterns, comments mentioning forbidden APIs, editor-only guards, injected defects, and boundary edge cases):

| Metric | Value |
|---|---|
| Precision | `0.9091` |
| Recall | `0.9091` |
| F1 | `0.9091` |
| False-Positive Rate (FPR) | `0.0909` |
| Confusion Matrix | `TP=10, FP=1, FN=1, TN=10` |
| Latency p50 / p95 | `0.1427 ms / 0.3806 ms` |

### Documented Edge-Case Failures
1. **`FP cpp-edge-01`:** Multi-line `UPROPERTY(...)` macro spanning 4 lines above a raw member pointer exceeds the 3-line lookback window and triggers `UE_GC_RAW_PTR`.
2. **`FN cpp-bad-07`:** Raw pointer assigned via `auto Loaded = Cast<UAnimMontage>(AssetPath.TryLoad())` outside a class member field is not caught by single-file member regex scanning.

## Pillar 3 — Build Regression CI Gate
Evaluated across 24 build pairs (12 genuine regressions with elevated GT/RT/GPU/memory/GC/PSO/overdraw vs 12 healthy builds with random seed variance):

| Metric | Value |
|---|---|
| True-Positive Regression Catch Rate | `1.0000` (`12 / 12`) |
| Noisy-Run False-Alarm Rate | `0.0000` (`0 / 12`) |

## Scale Data Storage Profiles (`scripts/build_scale_artifacts.py`)
| Profile | Parquet Rows | JSONL Rows | Parquet MB | JSONL MB | DuckDB MB | Total MB |
|---|---:|---:|---:|---:|---:|---:|
| `smoke` (measured) | `320,000` | `210,000` | `9.45` | `60.42` | `0.51` | `70.38` |
| `standard` (`--plan-only`) | `4,200,000` | `2,200,000` | `124.01` | `632.97` | `2.00` | `758.98` |
| `enterprise` (`--plan-only`) | `10,500,000` | `5,000,000` | `310.02` | `1,438.57` | `4.00` | `1,752.59` |
