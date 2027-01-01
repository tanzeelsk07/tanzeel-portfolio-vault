# ADR 0002: Krippendorff's Alpha Nominal & Ordinal Coincidence Matrix

## Status
Accepted

## Decision
Implement Krippendorff's Alpha directly in pure Python from the observed coincidence matrix with configurable `nominal` and `ordinal` distance functions, skipping single-rating items without dropping incomplete rows.

## Consequences
Zero heavy scientific dependencies (NumPy/SciPy unnecessary for IAA math) and full visibility into partial-overlap annotation cohorts.
