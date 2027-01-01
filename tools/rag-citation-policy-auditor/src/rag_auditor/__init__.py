"""rag-citation-policy-auditor: Multilingual RAG grounding and legal policy audit engine."""

from __future__ import annotations

from .config import Settings, get_settings
from .engine import audit_answer, audit_document, cosine
from .pipeline import run_audit

__version__ = "3.0.0"

__all__ = ["Settings", "__version__", "audit_answer", "audit_document", "cosine", "get_settings", "run_audit"]
