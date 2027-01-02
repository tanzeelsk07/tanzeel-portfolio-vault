# Telemetry Analysis & UEFN Audit Guide

## Frame-Time Metrics
- **Frame Budget Targets:** `16.67 ms` (60 FPS) and `8.33 ms` (120 FPS).
- **1% Low / 0.1% Low FPS:** Computed from the mean frame time of the slowest `ceil(N * 0.01)` and `ceil(N * 0.001)` frames respectively (`1000 / tail_mean_ms`), matching standard game-benchmarking methodology.
- **Bottleneck Classification:** Evaluates `GameThread`, `RenderThread`, `RHI`, and `GPU` durations per frame:
  - `Balanced`: highest timing `<= 8.33 ms` and within `12%` of runner-up.
  - `Mixed`: top two limiters within `8%` margin.
  - Otherwise returns the single slowest subsystem (`GameThread`, `RenderThread`, `RHI`, or `GPU`).

## Hitch Categorization Priority
1. **`GC_SPIKE`**: `gc_pause_ms >= 8.0` and frame exceeds 60 FPS budget.
2. **`SHADER_COMPILE`**: `pso_compiles > 0` and frame exceeds 60 FPS budget.
3. **`OVERDRAW_SPIKE`**: frame exceeds `max(budget_60 * 1.25, p50 * hitch_multiplier)` AND (`overdraw_ratio > 3.5` OR `draw_calls > 2500`).
4. **`FRAME_HITCH`**: frame exceeds hitch threshold without GC/PSO/overdraw trigger.

## UEFN 100K Island Memory & Spatial Audio
- Sums all asset tiers against `ceiling_units` (`100,000` default) with `PASS` / `WARN` (`>= 85%`) / `FAIL` (`> 100%`).
- Checks per-client network bandwidth (`kbps`) against budget ceiling.
- Projects normalized `(x, y)` coordinates onto a `1000 m × 1000 m` island span to flag `inner >= outer` radius errors and overlapping high-priority audio zones whose combined `max_voices` exceed `max_simultaneous_voices`.
