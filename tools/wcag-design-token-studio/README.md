# WCAG Design Token Studio

Production color-science engine, perceptual accessibility auditor, UX component validator, and W3C Design Tokens Community Group (DTCG) multi-target exporter.

[![CI](https://github.com/tanzeelsk07/wcag-design-token-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/tanzeelsk07/wcag-design-token-studio/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat-square)](./pyproject.toml)
[![Ruff](https://img.shields.io/badge/Code_Style-ruff-d7ff64?style=flat-square)](./ruff.toml)
[![mypy strict](https://img.shields.io/badge/Types-mypy_strict-2a6db0?style=flat-square)](./pyproject.toml)
[![Branch Coverage](https://img.shields.io/badge/Branch_Coverage-96.0%25-067647?style=flat-square)](./tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-067647?style=flat-square)](./LICENSE)
[![Scale Dataset v1.0.0](https://img.shields.io/badge/Release-Scale_Dataset_v1.0.0-6e40c9?style=flat-square)](https://github.com/tanzeelsk07/wcag-design-token-studio/releases/tag/v1.0.0)
[![Live Workbench](https://img.shields.io/badge/Live_Workbench-Open_App-0f62fe?style=flat-square)](https://tanzeelhussain.vercel.app/workbenches/wcag-studio)

## Capabilities

- **WCAG 2.1 & APCA-W3 (0.0.98G) Contrast Engine:** Exact sRGB linearization, symmetric luminance contrast (`[1.0, 21.0]`), AA / AAA / non-text UI (`3.0:1`) grading, and polarity-aware APCA `Lc` scoring.
- **OKLCH Perceptual Auto-Remediation:** `sRGB <-> Linear RGB <-> OKLab <-> OKLCH` transforms with binary-search gamut mapping and lightness binary search preserving hue and chroma (with optional strict `lock_chroma` enforcement).
- **Brettel / Viénot CVD Simulation:** Linear-RGB 3×3 transformation matrices for Protanopia, Deuteranopia, Tritanopia, and Rec.709 Achromatopsia plus pairwise OKLab `ΔE < 0.08` collision detection.
- **UX Component Accessibility Validators:** Audits focus-ring contrast (`>= 3.0:1`) and outline width (`>= 2.0px`), keyboard traps, ARIA labels, positive `tabindex`, web (`44×44 px`) and mobile (`48×48 px`) touch targets, fluid CSS `clamp()` typography, and WCAG 2.3.1 photosensitivity flash safety (`< 3 Hz`) + `prefers-reduced-motion`.
- **W3C DTCG Parser & 9 Target Exporters:** Parses flat or nested `$value` / `$type` JSON with `{alias.path}` resolution and cycle detection. Exports `css` (including `light-dark()`), `scss`, `tailwind` (`@theme`), `tailwind_json`, `w3c`, `figma`, `unreal_json` (Slate/UMG linear color), `unreal_ini`, and `android_xml`.
- **FastAPI Service, Typed SDK, Rich CLI & Offline Workbench:** Serves REST API + Prometheus `/metrics` + structured JSON logs on port `8004`, plus a static browser studio featuring Contrast Matrix, OKLCH Remediator, CVD Vision Lab, Accessible Component Gallery (Combat HUD, Error Modal, Radial Ability Wheel, Focus Menu, Refund Timeline), and DTCG Exporter.

## Architecture

```mermaid
flowchart LR
  Input["DTCG JSON / Theme Tokens / UX Spec"] --> DTCG["DTCG Parser & Alias Graph"]
  Input --> CS["Color Science Core (sRGB / OKLab / OKLCH)"]
  DTCG --> EXP["9 Target Exporters (CSS, Tailwind, Figma, Unreal Slate, Android)"]
  CS --> WCAG["WCAG 2.1 + APCA-W3 Lc"]
  CS --> REM["OKLCH Lightness Binary Search"]
  CS --> CVD["Vienot Linear CVD + OKLab Delta-E"]
  Input --> UX["UX Component Validators"]
  WCAG & REM & CVD & EXP & UX --> API["FastAPI (:8004) / CLI / Typed httpx SDK"]
  API --> OBS["Prometheus /metrics + Structured JSON Logs"]
  API --> UI["Browser Studio & Accessible Component Gallery"]
```

## Quickstart

```bash
# Install (editable + dev + scale extras)
pip install -e ".[dev,scale]"

# Run CLI commands
python wcag_audit.py --tokens tokens.json --min 4.5 --format summary
token-studio audit --tokens presets/obsidian_game_hud.tokens.json
token-studio remediate "#7a6445" "#0c131d" --wcag 4.5 --apca 60
token-studio cvd --tokens presets/cvd_safe_status_palette.tokens.json
token-studio export --tokens presets/obsidian_game_hud.tokens.json --format unreal_json

# Start FastAPI server + browser UI on http://127.0.0.1:8004
token-studio serve --host 127.0.0.1 --port 8004
```

Or with Docker Compose:

```bash
docker compose up --build
```

Open `index.html` directly in a browser for offline mode (zero backend required), or enter `http://127.0.0.1:8004` in the top bar **API** field to switch seamlessly to the live FastAPI backend.

## Reproducible Benchmarks

Executed via `python scripts/run_benchmark.py` against `data/` (`870.1 KiB`, `seed=202705..202707`):

### OKLCH Remediation (`n = 1,800` pairs)

| Category | Pairs | Achieved | Pass Rate | Mean `\|ΔL\|` | Mean `\|ΔC\|` | Mean `\|ΔH\|` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `already_compliant` | 300 | 300 | 100.00% | 0.0000 | 0.0000 | 0.00° |
| `web_light_remediable` | 300 | 300 | 100.00% | 0.1452 | 0.0041 | 0.42° |
| `web_dark_remediable` | 300 | 300 | 100.00% | 0.3907 | 0.0016 | 0.45° |
| `game_hud_remediable` | 300 | 300 | 100.00% | 0.2677 | 0.0046 | 0.33° |
| `constrained_chroma_lock` | 300 | 184 | 61.33% | 0.3737 | 0.0978 | 33.34° |
| `constrained_midtone_aaa` | 300 | 0 | 0.00% | 0.4537 | 0.1067 | 90.33° |
| **Overall** | **1,800** | **1,384** | **76.89%** | **0.2718** | **0.0358** | — |

- **Latency:** `p50 = 0.6323 ms`, `p95 = 1.1415 ms`
- **Throughput:** `1,680.1 pairs/sec`
- **Peak RSS:** `29.18 MB`
- **Honest Physical Limits:** Midtone surfaces (`#6c737f`, `#757575`, `#867056`, `#5d6f7a`) mathematically cap contrast around `~4.5–5.3:1` against pure `#000000`/`#ffffff`, so WCAG AAA (`7.0:1`) is correctly returned as `achieved=false` (`constrained_unachieved`).

### CVD Separation (`ΔE >= 0.08`, 4 modes × 6 token pairs = 24 mode-pairs/palette)

| Suite | Palettes | Total Mode-Pairs | Separable Pairs | Separation Rate |
| --- | ---: | ---: | ---: | ---: |
| `collision_trap` (classic red-green) | 280 | 6,720 | 5,445 | 81.03% |
| `cvd_safe` (luminance + hue separated) | 140 | 3,360 | 3,248 | 96.67% |

### UX Component Audits (`n = 360`)

- **Passed:** `162` | **Failed:** `198` (catches injected focus-ring/ARIA/tab-order/flash/reduced-motion violations plus real undersized touch targets such as `36×36 px` slider thumbs and `32×32 px` minimap pins).

## Multi-Tier Scale Artifacts

`scripts/build_scale_artifacts.py` writes deterministic JSONL + Snappy Parquet datasets into gitignored `artifacts/`:

| Profile | Rows | JSONL | Parquet | Total |
| --- | ---: | ---: | ---: | ---: |
| `smoke` (verified on disk) | 200,000 | 60.58 MB | 2.22 MB | **62.80 MB** |
| `standard` (`--plan-only`) | 1,250,000 | ~379.09 MB | ~14.31 MB | **~393.39 MB** |
| `enterprise` (`--plan-only`) | 2,400,000 | ~727.84 MB | ~27.47 MB | **~755.31 MB** |

## Built-In Presets

- `presets/obsidian_game_hud.tokens.json` — High-contrast dark combat HUD, boss arena, and relic pedestal palette.
- `presets/enterprise_saas_editorial.tokens.json` — Warm-paper light theme for editorial SaaS dashboards.
- `presets/cvd_safe_status_palette.tokens.json` — Okabe-Ito-inspired status tokens verified across 4 CVD modes.
- `presets/error_and_refund_states.tokens.json` — Diegetic error modal and transactional refund timeline state tokens.

## Documentation

- [Architecture](docs/architecture.md)
- [Color Science](docs/color-science.md)
- [Exporters & W3C DTCG](docs/exporters.md)
- [UX Accessibility Validators](docs/ux-validators.md)
- [API Reference](docs/api-reference.md)
- [SDK Guide](docs/sdk-guide.md)
- [Benchmarks & Limits](docs/benchmarks.md)
- [Operations Runbook](docs/operations-runbook.md)
- [Threat Model](docs/threat-model.md)
- ADRs: [0001 OKLCH Remediation](docs/adrs/0001-oklch-perceptual-remediation.md), [0002 Viénot CVD Matrices](docs/adrs/0002-vienot-linear-cvd-matrices.md), [0003 DTCG Alias Graph](docs/adrs/0003-dtcg-alias-graph-resolution.md)

## License

MIT License — see `LICENSE`.
