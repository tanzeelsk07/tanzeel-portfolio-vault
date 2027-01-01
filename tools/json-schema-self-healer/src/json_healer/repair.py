"""Compatibility shim delegating text repair and diffing to lexer, parser, and patch modules."""

from __future__ import annotations

import json

from .parser import parse_tolerant
from .patch import unified_diff


def repair_text(raw: str) -> tuple[str, list[str]]:
    """Parse raw malformed JSON text via the fault-tolerant parser and emit canonical JSON."""
    outcome = parse_tolerant(raw)
    repairs = [s.kind for s in outcome.steps]
    if not outcome.ok or outcome.unrecoverable:
        return raw, repairs
    return json.dumps(outcome.value, indent=2, ensure_ascii=False, allow_nan=False), repairs


__all__ = ["repair_text", "unified_diff"]
