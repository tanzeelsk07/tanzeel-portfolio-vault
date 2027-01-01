# Benchmarks & Physical Edge-Case Limits

All figures below were reproduced directly by `python scripts/run_benchmark.py` and `python scripts/build_scale_artifacts.py`.

## Dataset Composition (`data/`, 870.1 KiB)

- `theme_remediation_benchmark.json` — 1,800 pairs across 6 balanced categories (300 each): `already_compliant`, `web_light_remediable`, `web_dark_remediable`, `game_hud_remediable`, `constrained_chroma_lock`, and `constrained_midtone_aaa`.
- `cvd_palette_suite.json` — 420 4-token status palettes (280 classic red-green collision traps, 140 luminance- and hue-separated palettes).
- `ux_component_audit_fixtures.json` — 360 component audit specs derived from web/mobile/game-UI patterns.
- `dtcg_multi_brand_aliases.json` — Nested DTCG alias trees plus invalid/cycle regression fixtures.

## Measured Outcomes

- **Standard & Game-HUD Remediable (`n = 900`):** 100.00% achieved, mean hue drift `<= 0.45°`, mean chroma drift `<= 0.0046`.
- **Constrained Chroma Lock (`n = 300`):** 61.33% achieved (`184 / 300`). High-chroma targets against midtone surfaces cannot hit WCAG 9:1–12:1 without reducing saturation.
- **Constrained Midtone AAA (`n = 300`):** 0.00% achieved (`0 / 300`). Pure black/white cannot exceed `~5.3:1` against midtone `#6c737f`/`#757575`/`#867056`/`#5d6f7a`. Fallback emits achromatic edge `#000000`/`#ffffff`, explaining the large `mean |ΔH| = 90.33°` when hue collapses to `0°`.
- **Latency & Footprint:** `p50 = 0.6323 ms`, `p95 = 1.1415 ms`, `1,680.1 pairs/sec`, peak RSS `29.18 MB`.
- **CVD Auditing:** Classic red-green palettes drop to `81.03%` separation (`1,275` colliding mode-pairs flagged), whereas luminance-separated palettes reach `96.67%`.

## Scale Profile Storage Verification

| Profile | Rows | Actual / Estimated Size | Notes |
| --- | ---: | ---: | --- |
| `smoke` | 200,000 | **62.80 MB** actual | `60.58 MB` JSONL + `2.22 MB` Snappy Parquet |
| `standard` | 1,250,000 | **393.39 MB** planned | Verified via `--plan-only` |
| `enterprise` | 2,400,000 | **755.31 MB** planned | Verified via `--plan-only` |
