# Data Dictionary

## Core Ledger Tables (`migrations/001_initial_ledger.sql` – `002_idempotent_batches.sql`)

### `upi_tx`
| Column | Type | Description |
| :--- | :--- | :--- |
| `tx_id` | `TEXT PK` | Unique UPI/wallet transaction identifier |
| `ref_id` | `TEXT` | Normalized 12-digit NPCI RRN/UTR or explicit reference |
| `tx_date` | `TEXT` | IST-normalized timestamp (`YYYY-MM-DD HH:MM:SS`) |
| `month` | `TEXT` | Derived `YYYY-MM` partition key |
| `merchant` | `TEXT` | NFKC-normalized merchant display name |
| `vpa` | `TEXT` | Lowercased UPI Virtual Payment Address if available |
| `category` | `TEXT` | Explicit or keyword-inferred spend category |
| `tx_type` | `TEXT` | `DEBIT`, `CREDIT`, `REFUND`, `CHARGEBACK`, `REVERSAL` |
| `status` | `TEXT` | `COMPLETED`, `SETTLED`, `PENDING`, `REVERSED`, `FAILED` |
| `amount` | `REAL` | INR amount rounded to 2 decimal places (paise precision) |
| `institution` | `TEXT` | Source wallet/app (`phonepe`, `gpay`, `paytm`, `generic_upi`) |
| `currency` | `TEXT` | ISO currency code (`INR`) |

### `bank_tx`
| Column | Type | Description |
| :--- | :--- | :--- |
| `bank_id` | `TEXT PK` | Unique bank statement line identifier |
| `ref_id` | `TEXT` | Extracted or explicit UTR / RRN / Cheque reference |
| `tx_date` | `TEXT` | Value/posting timestamp normalized to IST |
| `status` | `TEXT` | Settlement status (`SETTLED`, `PENDING`, `FAILED`, `REVERSED`) |
| `amount` | `REAL` | Absolute INR settlement amount |
| `institution` | `TEXT` | `hdfc`, `sbi`, `icici`, `axis`, `kotak`, `generic_bank` |
| `narration` | `TEXT` | Raw bank particulars / narration text |
| `merchant_hint` | `TEXT` | Extracted merchant token for fuzzy matching |

### `findings`
Stores every explainable anomaly with `finding_id`, `batch_id`, `code`, `severity`, `stage`, `risk_score` (`0–100`), JSON `reason_codes`, `recommended_action`, `amount_delta`, and JSON `matched_ids`.

### `match_links`
Audit trail connecting `upi_tx_ids` to `bank_ids` with `match_type` (`exact_utr`, `exact_rounding`, `refund_pair`, `split_payment`, `fuzzy_window`), `confidence` (`0–1`), and `settlement_lag_hours`.

### `reconciliation_batches` & `quarantine_rows`
Audit tables tracking idempotent batch summaries, match rates, SLA lags, and malformed rows isolated during ingestion.
