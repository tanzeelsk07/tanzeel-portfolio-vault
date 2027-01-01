# ADR 0002: Revenue-Conserving Multi-Touch Attribution

## Status
Accepted

## Decision
Compute per-journey normalized weights summing exactly to `1.0` across all 5 attribution models so aggregate channel totals conserve conversion revenue (`error < 1e-9`).
