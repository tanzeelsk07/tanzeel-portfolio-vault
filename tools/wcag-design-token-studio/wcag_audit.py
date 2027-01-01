#!/usr/bin/env python3
"""Thin single-source-of-truth CLI & compatibility wrapper for token_studio.

All color science, WCAG 2.1, APCA Lc, OKLCH remediation, CVD simulation,
UX validators, and W3C DTCG exporters live exclusively inside ``src/token_studio/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from token_studio.cli import main_legacy as main  # noqa: E402
from token_studio.engine import audit_palette, contrast_ratio, grade_contrast, rel_luminance  # noqa: E402

__all__ = ["audit_palette", "contrast_ratio", "grade_contrast", "main", "rel_luminance"]

if __name__ == "__main__":
    raise SystemExit(main())
