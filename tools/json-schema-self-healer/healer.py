#!/usr/bin/env python3
"""Thin single-source-of-truth CLI & compatibility wrapper for json_healer.

All lexing, parsing, Draft 2020-12 validation, schema healing, RFC 6902 diffing,
and coding-AI evaluation live exclusively inside ``src/json_healer/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from json_healer.cli import main  # noqa: E402
from json_healer.compat import heal_and_validate, repair_json_text, validate_schema  # noqa: E402

__all__ = ["heal_and_validate", "main", "repair_json_text", "validate_schema"]

if __name__ == "__main__":
    raise SystemExit(main())
