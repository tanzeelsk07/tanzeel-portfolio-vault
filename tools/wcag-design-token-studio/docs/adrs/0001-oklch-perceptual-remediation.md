# ADR 0001: OKLCH Perceptual Auto-Remediation

## Status
Accepted

## Context
Legacy RGB linear interpolation shifts hue and muddies perceived saturation when darkening or lightening UI colors toward WCAG thresholds.

## Decision
Perform remediation via binary search over OKLCH lightness (`L`) while holding hue (`H`) and chroma (`C`) fixed, binary-searching `C` back into sRGB gamut only when out of gamut. Provide `lock_chroma=True` for strict brand governance where returning `achieved=False` is preferable to unauthorized desaturation.

## Consequences
Achieves `< 0.5°` mean hue drift on remediable web and game-HUD themes while transparently reporting mathematically unattainable targets against midtone surfaces.
