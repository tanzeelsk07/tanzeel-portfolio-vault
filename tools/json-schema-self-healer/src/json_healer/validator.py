"""Compatibility shim delegating schema validation to schema_healer.validator."""

from __future__ import annotations

from .schema_healer.validator import _matches_type, validate

__all__ = ["_matches_type", "validate"]
