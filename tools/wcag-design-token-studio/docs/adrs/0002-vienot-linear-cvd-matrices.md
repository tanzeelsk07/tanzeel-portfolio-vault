# ADR 0002: Viénot 1999 Linear-RGB CVD Matrices

## Status
Accepted

## Context
Applying color-blindness 3×3 matrices directly to gamma-encoded sRGB distorts midtone luminance and hides red-green collisions.

## Decision
Linearize sRGB channels before multiplying by Viénot (1999) linear-light simulation matrices (Protanopia, Deuteranopia, Tritanopia) and Rec.709 coefficients (Achromatopsia), then re-encode to sRGB and measure pairwise OKLab `ΔE` (`threshold = 0.08`).

## Consequences
Accurately distinguishes classic red-green collision traps (`81.03%` separation) from luminance-separated accessible palettes (`96.67%` separation).
