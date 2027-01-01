# Color Science Reference

## 1. sRGB Linearization & WCAG 2.1

Channel values `c` in `[0, 1]` are linearized using the IEC 61966-2-1 threshold (`0.04045`):

- `c_lin = c / 12.92` if `c <= 0.04045`
- `c_lin = ((c + 0.055) / 1.055) ^ 2.4` otherwise

Relative luminance uses ITU-R BT.709 coefficients (`0.2126 R + 0.7152 G + 0.0722 B`). WCAG contrast ratio is strictly symmetric and bounded in `[1.0, 21.0]`.

## 2. APCA-W3 (0.0.98G)

APCA computes signed perceptual contrast `Lc`: positive for dark text on light surfaces (BoW), negative for light text on dark surfaces (WoB). Grades map `|Lc|`:

- `>= 90`: `Lc90_BODY_PREF`
- `>= 75`: `Lc75_BODY`
- `>= 60`: `Lc60_CONTENT`
- `>= 45`: `Lc45_LARGE`
- `>= 30`: `Lc30_SPOT`

## 3. OKLab / OKLCH Perceptual Space

Transforms follow Björn Ottosson's LMS cube-root model. When `oklch_to_hex(..., preserve_hue=True)` encounters out-of-gamut linear RGB values, chroma is binary-searched down (16 iterations) inside sRGB `[0, 1]` without drifting hue angle.

## 4. OKLCH Auto-Remediation

`remediate_oklch` runs:

1. Immediate compliance short-circuit (`already_compliant`).
2. 18-step lightness binary search along the preferred direction (lighten on dark surfaces with luminance `< 0.35`, darken otherwise), then the opposite direction, preserving chroma and hue.
3. Optional chroma relaxation across scales `(0.7, 0.4, 0.15, 0.0)` when `lock_chroma=False`.
4. Explicit honest return `achieved=False` (`constrained_unachieved`) when physical luminance bounds prevent meeting the requested ratio.

## 5. Viénot 1999 CVD Simulation

Protanopia, Deuteranopia, and Tritanopia matrices operate in **linear RGB** (never gamma-encoded sRGB), followed by Rec.709 luminance projection for Achromatopsia. Pairwise perceptual separation computes Euclidean OKLab `ΔE` (`threshold = 0.08`).
