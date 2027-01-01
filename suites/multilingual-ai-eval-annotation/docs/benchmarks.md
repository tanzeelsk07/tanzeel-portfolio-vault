# Benchmarks & Edge-Case Analysis

Measured directly by `python scripts/run_benchmark.py` (`data/` = `856.2 KiB`, `seed=202706`, peak RSS `33.55 MB`).

- **IAA Sensitivity:** Ordinal Krippendorff's `α` rewards near-neighbor agreement on `high_agreement` (`0.9481` vs Cohen `0.8067`) while penalizing wide `1↔5` jumps in `moderate_agreement` (`0.3034` vs Cohen `0.4523`) and collapsing on `noisy_random` (`0.0053`).
- **Coding-AI Policy Calibration:** During initial benchmarking, allowing `HIGH` findings to pass dropped precision to `0.3333` (`mutable_default` and `cpp_raw_ptr` slipped past `>= 70`). Tightening `HIGH` to `-32.0` + blocking gate raised accuracy/precision/recall/F1 to `1.0` across all `40` cases while keeping `5/5` infinite-loop timeouts bounded at `0.35s`.
- **Multilingual Parity Limit:** `n = 240` EN↔HI/MR pairs reached `P = 1.0`, `R = 0.75`, `F1 = 0.8571`. The Hinglish sample with an inserted `nahi` flipped polarity relative to its source and was correctly rejected as non-equivalent.
- **Storage Profiles (`artifacts/`):** `smoke` = `66.82 MB` verified (`140,000` rows); `standard` = `~885.68 MB` planned (`1,850,000` rows); `enterprise` = `~1,914.98 MB` planned (`4,000,000` rows).
