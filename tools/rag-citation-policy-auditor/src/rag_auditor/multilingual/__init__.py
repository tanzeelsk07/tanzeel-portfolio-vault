"""Multilingual text normalization, script detection, stopwords, and claim splitting."""

from .splitter import ClaimSpan, split_claims
from .stopwords import (
    ABSOLUTE_TERMS,
    CROSS_SCRIPT_CONCEPTS,
    EXCEPTION_TERMS,
    NEGATION_TERMS,
    STOPWORDS_ALL,
    canonicalize_concept,
)
from .unicode_norm import detect_language, normalize_digits, normalize_unicode

__all__ = [
    "ABSOLUTE_TERMS",
    "CROSS_SCRIPT_CONCEPTS",
    "ClaimSpan",
    "EXCEPTION_TERMS",
    "NEGATION_TERMS",
    "STOPWORDS_ALL",
    "canonicalize_concept",
    "detect_language",
    "normalize_digits",
    "normalize_unicode",
    "split_claims",
]
