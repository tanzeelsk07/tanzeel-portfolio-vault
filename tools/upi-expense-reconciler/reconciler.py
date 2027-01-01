#!/usr/bin/env python3
"""Thin single-source-of-truth CLI & compatibility wrapper for upi_reconciler.

All parsing, reconciliation, SQLite persistence, and reporting logic lives
exclusively inside ``src/upi_reconciler/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from upi_reconciler.cli import main  # noqa: E402
from upi_reconciler.compat import (  # noqa: E402
    format_csv,
    format_markdown,
    load_csv_rows,
    persist_sqlite,
    reconcile_records,
)

__all__ = [
    "format_csv",
    "format_markdown",
    "load_csv_rows",
    "main",
    "persist_sqlite",
    "reconcile_records",
]

if __name__ == "__main__":
    raise SystemExit(main())
