# ADR 0001: Telemetry Percentiles & Bottleneck Classification Model

## Status
Accepted

## Context
Average FPS hides severe combat stutters and GC/shader hitches. Engineers need deterministic 1% low / 0.1% low tail FPS plus actionable subsystem attribution.

## Decision
- Compute `1% low FPS` and `0.1% low FPS` from the arithmetic mean frame time of the slowest `ceil(N * 0.01)` and `ceil(N * 0.001)` frames (`1000 / mean_ms`).
- Classify frames as `Balanced` when the top limiter is `<= 8.33 ms` and within `12%` of the second limiter, `Mixed` when top two limiters are within `8%`, and single-subsystem otherwise.

## Consequences
CI gates catch stutter regressions even when average FPS changes minimally.
