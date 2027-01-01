# NPCI UPI Response Codes & Settlement Reconciliation Mapping

Common operational scenarios observed across Indian issuing/acquiring banks and how they map onto reconciliation finding codes:

| Scenario | Typical Bank / App State | Reconciliation Finding | Severity | Action |
| :--- | :--- | :--- | :--- | :--- |
| Deemed Approved / Timeout (`U16`, `BT`) | UPI app shows `COMPLETED`, bank ledger holds `PENDING` | `PENDING_VS_SETTLED` | `CRITICAL` | Poll NPCI status check API before confirming merchant fulfillment. |
| Auto-Reversal Pending (`RB`, `U30`) | UPI app shows `REVERSED`, bank remains `SETTLED` | `REVERSAL_STILL_DEBITED` | `HIGH` | Escalate reversal tracking via UTR/RRN against acquiring bank T+1/T+5 window. |
| Customer Double-Tap | Two distinct UTRs, same merchant + INR amount within 30 min | `DUPLICATE_DEBIT` | `HIGH` | Validate intent and initiate refund on the second UTR. |
| Missing Settlement Batch | App `COMPLETED`, absent from bank statement | `MISSING_IN_BANK` | `HIGH` | Confirm bank export cut-off; check next cycle before raising dispute. |
| Fee / GST / Partial Capture Delta | Both settled, `abs(upi - bank) > rounding_tolerance` | `AMOUNT_MISMATCH` | `MEDIUM` | Break down gateway fee, GST, or partial shipment capture. |
| Unmapped Bank Credit | Present on bank statement, absent in UPI export | `ORPHAN_BANK_ENTRY` | `MEDIUM` | Cross-check alternate UPI handle or NEFT/IMPS feed. |
| T+2+ Settlement Delay | Matched settled pair with lag `> 48h` | `SLA_BREACH` | `LOW` | Track issuing-bank cohort SLA breach trend in DuckDB `/v1/analytics/sla`. |
| Paisa Rounding | `0 < abs(upi - bank) <= 0.05` | `ROUNDING_DIFF` | `LOW` | Post rounding delta to automated reconciliation adjustment ledger. |
| Unpaired Chargeback | Chargeback debit with no matching prior debit in window | `CHARGEBACK_UNMATCHED` | `HIGH` | Expand historical lookup range and assemble merchant receipt evidence. |
