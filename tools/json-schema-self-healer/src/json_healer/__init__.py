"""json-schema-self-healer: Fault-tolerant LLM JSON lexer, parser, and Draft 2020-12 healer."""

from __future__ import annotations

from .config import Settings, get_settings
from .pipeline import heal_document
from .schema_healer.validator import validate

__version__ = "3.0.0"

__all__ = ["Settings", "__version__", "get_settings", "heal_document", "validate"]
