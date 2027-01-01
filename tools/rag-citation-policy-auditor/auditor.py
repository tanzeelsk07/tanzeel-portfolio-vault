#!/usr/bin/env python3
"""Thin single-source-of-truth CLI & compatibility wrapper for rag_auditor.

All multilingual claim splitting, citation verification, grounding scorers,
policy DSL rules, SQLite storage, and reporting live exclusively in ``src/rag_auditor/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from rag_auditor.cli import main  # noqa: E402
from rag_auditor.engine import audit_answer, format_markdown, split_sentences  # noqa: E402

__all__ = ["audit_answer", "format_markdown", "main", "split_sentences"]

if __name__ == "__main__":
    raise SystemExit(main())
