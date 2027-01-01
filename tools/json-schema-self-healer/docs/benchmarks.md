# Benchmark Methodology & Reproduction

## Dataset

- **Committed Benchmark Slice:** `data/adversarial_benchmark.json` (1,440 cases = 120 × 12 taxonomies, deterministic seed `202603`, `realistic_hard_cases=True`).
- **Coding-AI Eval Slice:** `data/coding_eval_samples.json` (384 multi-candidate samples covering `defect_report`, `sql_query_call`, `cpp_patch_envelope`, and `python_eval_result`).
- **Target Schema:** `defect_report` (required: `tool`, `severity`, `line`, `fix`; `additionalProperties: false`).

## Running Locally

```bash
python scripts/run_benchmark.py
```

Outputs full JSON telemetry to `artifacts/benchmark_report.json` (gitignored) and stdout.

## Measured Results (Python 3.12, single-threaded)

| Policy | TP | FP | FN | TN | Precision | Recall | F1 | Mean | p50 | p95 | p99 | Req/s | Peak RAM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `strict` | 923 | 0 | 157 | 360 | 1.0000 | 0.8546 | 0.9216 | 1.84 ms | 1.87 ms | 2.39 ms | 2.73 ms | 528.6 | 0.15 MB |
| `permissive` | 1001 | 0 | 79 | 360 | 1.0000 | 0.9269 | 0.9620 | 2.36 ms | 2.22 ms | 3.74 ms | 4.36 ms | 414.1 | 0.15 MB |

## Scale Artifact Verification

Use `scripts/build_scale_artifacts.py`:
- `--profile smoke`: generates 55,000 adversarial records across 2 JSONL shards + `healed_eval_slice.jsonl` + `manifest.json` into `artifacts/scale_smoke/`.
- `--profile standard --plan-only`: prints sizing plan for 520,000 records (8 shards).
- `--profile enterprise --plan-only`: prints sizing plan for 1,100,000 records (16 shards).

All generated datasets reside under gitignored `artifacts/`.
