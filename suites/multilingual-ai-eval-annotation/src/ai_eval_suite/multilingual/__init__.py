"""Multilingual NLP toolkit for English, Hindi, Marathi, Hinglish, and Marathi-English."""

from .normalize import normalize_text
from .parity import audit_multilingual
from .scripts import profile_script

__all__ = ["audit_multilingual", "normalize_text", "profile_script"]
