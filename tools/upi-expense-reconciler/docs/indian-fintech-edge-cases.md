# Indian Fintech & UPI Edge Cases Handled

| Category | Real-World Pattern | How `upi-expense-reconciler` Handles It |
| :--- | :--- | :--- |
| **Currency formatting** | `₹1,842.50`, `Rs. 1,25,000.00`, `INR 450 Dr`, `(500.25)` | `parse_inr_amount()` strips currency glyphs/labels, Indian lakh/crore commas, `DR/CR` suffixes, and parenthesized negatives using `Decimal`. |
| **Date & timezone variance** | `02/10/26`, `03-Oct-2026`, `2026-10-03 14:10:00 IST`, ISO `Z` UTC | `parse_ist_datetime()` parses 20+ formats and converts offset timestamps strictly into IST (`UTC+05:30`). |
| **Banner metadata rows** | HDFC/ICICI CSVs prepend account number / period headers above the real header row | `load_raw_rows_from_text()` scans the first 20 rows until finding the first header line with `>=3` non-empty cells. |
| **Encoding quirks** | UTF-8 BOM (`\ufeff`), non-breaking spaces (`\u00a0`), Windows-1252 legacy exports | Resilient multi-encoding reader (`utf-8-sig` → `utf-8` → `cp1252` → `latin-1`) + NFKC Unicode normalization. |
| **Free-form narration parsing** | `UPI/DR/610000001001/SWIGGY@ICICI/PAY` | Extracts 12-digit NPCI RRN/UTR tokens, `REF-XXXX` references, VPA handles, and readable merchant hints. |
| **Corrupt / partial rows** | Text inside amount column (`bad_amt`), blank timestamps | Never aborts batch; isolates offending row into `quarantine_rows` with row number, reason, and raw snippet. |
| **Duplicate debit bursts** | Customer taps Pay twice within 1–30 minutes for the same merchant/amount | Bucketed `(merchant, amount_paise)` sliding window catches duplicates in near-linear time. |
| **Pending vs. settled drift** | UPI app shows `COMPLETED`, bank ledger still shows `PENDING` | Flagged as `CRITICAL` (`PENDING_VS_SETTLED`, base risk `88`). |
| **Reversal still debited** | UPI app marks `REVERSED`, bank ledger remains `SETTLED` | Flagged as `HIGH` (`REVERSAL_STILL_DEBITED`, base risk `82`). |
| **Paisa rounding / fee deltas** | `₹349.98` vs `₹350.00` or convenience fee mismatch | Distinguishes `ROUNDING_DIFF` (`<= tolerance`) from material `AMOUNT_MISMATCH`. |
| **Split payments** | Two or more UPI debits combined into one merchant settlement | Bounded DFS subset-sum solver (`2..split_max_legs`) links legs into a single `MatchLink`. |
| **Delayed settlement SLA** | Settlement posted >48h after transaction timestamp | Emits `SLA_BREACH` and tracks `avg` / `p95` lag hours per bank. |
