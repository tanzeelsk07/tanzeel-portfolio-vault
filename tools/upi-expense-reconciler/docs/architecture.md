# System Architecture — UPI Expense & Settlement Reconciler

## High-Level Component Diagram

```mermaid
flowchart LR
  subgraph Inputs["Multi-Bank & UPI Exports (CSV / TSV / JSON)"]
    H["HDFC · SBI · ICICI · Axis · Kotak"]
    U["PhonePe · GPay · Paytm · Generic"]
  end

  subgraph Core["upi_reconciler Core Engine (Python 3.11+)"]
    P["parsers/\n(Header fingerprint, IST, INR, quarantine)"]
    Q["quality/\n(Schema drift, nulls, IQR/MAD outliers, entropy)"]
    E["engine/\n(6-stage matcher + risk scorer)"]
    R["reporters.py\n(JSON, CSV, Markdown, HTML)"]
  end

  subgraph Storage["Dual-Engine Storage"]
    S["SQLite WAL Ledger\n(migrations/001..004, idempotent batches)"]
    D["DuckDB OLAP Warehouse\n(sql/analytics/*.sql, Parquet scans)"]
  end

  subgraph Interfaces["Delivery Surfaces"]
    CLI["CLI (reconciler.py / upi-reconcile)"]
    API["FastAPI REST API (:8001)\n(/v1/*, /health, /metrics, OpenAPI 3.1)"]
    SDK["Typed httpx SDK\n(sync + async)"]
    WEB["Precision Editorial Workbench\n(index.html + web/)"]
  end

  Inputs --> P --> Q --> E --> R
  E --> S
  S --> D
  P -.->|parquet| D
  CLI --> Core
  API --> Core
  API --> S
  API --> D
  SDK --> API
  WEB -.->|static mode| WEB
  WEB -->|live mode| API
```

## Six-Stage Reconciliation Pipeline

1. **Stage 0 — Hygiene & Velocity (`duplicate_velocity` / `hygiene`):** Flags negative amounts and high-value transactions above `high_value_threshold_inr`. Computes gross/refund/net totals for settled rows and checks bucketed `(merchant, amount_paise)` sliding windows for duplicate debits within `duplicate_window_minutes`.
2. **Stage 1 — Exact UTR / RRN Matching (`exact_utr`):** Deterministic O(1) hash join on normalized `ref_id`. Detects `PENDING_VS_SETTLED`, `REVERSAL_STILL_DEBITED`, `AMOUNT_MISMATCH`, and `ROUNDING_DIFF` within `rounding_tolerance_inr`.
3. **Stage 2 — Refund & Chargeback Pairing (`refund_pairing`):** Pairs settled refunds and chargebacks to prior settled debits at the same merchant where `debit_amount >= refund_amount`. Unpaired chargebacks emit `CHARGEBACK_UNMATCHED`.
4. **Stage 3 — Split-Payment Aggregation (`split_payment`):** Bounded DFS subset-sum matcher (up to `split_max_legs`, default 4) reconciling 2–4 same-day UPI debits against a single consolidated bank settlement.
5. **Stage 4 — Fuzzy Window & Merchant Matching (`fuzzy_matching`):** Matches unmatched settled UPI rows against bank entries by paise-tolerance amount, `fuzzy_window_minutes`, and blended token-Jaccard + Levenshtein similarity (incorporating VPA local-parts). Low-confidence matches emit `FUZZY_MATCH_REVIEW`.
6. **Stage 5 & 6 — SLA Audit & Orphan Classification (`settlement_sla`, `orphan_audit`):** Flags settled lags exceeding `settlement_sla_hours`, settled UPI rows missing from bank (`MISSING_IN_BANK`), and unreferenced bank credits (`ORPHAN_BANK_ENTRY`).

## Explainable Risk Scoring

Every finding receives a clamped `0..100` risk score combining base anomaly severity with additive modifiers:
- `+10` (`EXCEEDS_HIGH_VALUE_LIMIT`) when transaction amount `>= high_value_threshold_inr`
- `+8` (`LARGE_INR_DISCREPANCY`) when `amount_delta >= 500`, else `+4` (`MATERIAL_INR_DELTA`) when `>= 50`
- `+6` (`EXCEEDS_SETTLEMENT_SLA`) when settlement lag exceeds `settlement_sla_hours`

Each finding stores `reason_codes` and `recommended_action` in SQLite and exports them across JSON, CSV, Markdown, and HTML.
