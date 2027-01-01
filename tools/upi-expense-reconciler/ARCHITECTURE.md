# Architecture — UPI Expense & Bank Settlement Reconciler

## System Overview
`upi-expense-reconciler` separates pure domain logic (`src/upi_reconciler/`) from I/O adapters, reporters, and the zero-build companion browser UI (`index.html`).

```mermaid
flowchart LR
  A["UPI CSV"] --> P["parser.py"]
  B["Bank CSV"] --> P
  P --> R["rules.py (9 anomaly checks)"]
  R --> S["store.py (SQLite + SQL Views)"]
  R --> O["reporters.py (JSON/MD/CSV/HTML)"]
```

## Module Boundaries
- **Domain & Models:** Typed dataclasses with zero I/O side effects so rules stay deterministically unit-testable.
- **CLI Layer (`cli.py`):** Argument parsing, exit codes, and multi-format report dispatch.
- **Reporters:** Self-contained formatters outputting JSON, Markdown, CSV, or standalone HTML without external runtime packages.
