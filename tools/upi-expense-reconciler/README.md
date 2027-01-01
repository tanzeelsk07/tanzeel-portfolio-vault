# UPI Expense & Bank Settlement Reconciler

[![Live App](https://img.shields.io/badge/Live_App-GitHub_Pages-e8b86d?style=flat-square)](https://tanzeelsk07.github.io/upi-expense-reconciler/)

Real-world zero-dependency **Python 3 + SQLite CLI** AND **interactive browser app** that reconciles UPI expense exports against bank settlement CSVs.

## Detects 7 Discrepancy Classes
`DUPLICATE_DEBIT` · `PENDING_VS_SETTLED` · `REVERSAL_STILL_DEBITED` · `AMOUNT_MISMATCH` · `ROUNDING_DIFF` · `MISSING_IN_BANK` · `ORPHAN_BANK_ENTRY`

## Usage (Python CLI)
```bash
python3 reconciler.py --upi data/sample_upi.csv --bank data/sample_bank.csv --db ledger.sqlite --format md
python3 -m unittest discover -s tests -v
```
