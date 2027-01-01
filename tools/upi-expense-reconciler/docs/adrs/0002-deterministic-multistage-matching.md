# ADR-0002: Deterministic Multi-Stage Matching Over Probabilistic ML

- **Status:** Accepted
- **Date:** 2027-01-01

## Context
Finance operations teams auditing UPI disputes and bank settlements require reproducible, auditable explanations for every flagged mismatch. Black-box ML classifiers complicate dispute escalation with acquiring banks and NPCI.

## Decision
Implement a **6-stage deterministic reconciliation engine** (`exact_utr` → `refund_pairing` → `split_payment` → `fuzzy_matching` → `settlement_sla` → `orphan_audit`) with explicit reason codes, configurable tolerances, and exact audit `match_links`.

## Consequences
- Identical inputs always yield identical `batch_id`, findings, risk scores, and evaluation metrics.
- Every finding carries machine-readable `reason_codes` and remediation instructions.
- Fuzzy and split-payment stages remain optional flags so strict exact-UTR accounting runs can disable them explicitly.
