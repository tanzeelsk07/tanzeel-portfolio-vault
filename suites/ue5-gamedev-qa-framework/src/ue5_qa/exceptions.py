"""Domain exception hierarchy for ue5_qa."""

from __future__ import annotations


class Ue5QaError(Exception):
    """Base error for UE5 QA framework operations."""


class TraceParseError(Ue5QaError):
    """Raised when telemetry CSV or JSON input is empty or structurally invalid."""


class RubricInputError(Ue5QaError):
    """Raised when an unsupported language or invalid source submission is passed."""


class UefnManifestError(Ue5QaError):
    """Raised when a UEFN memory or audio-zone manifest fails validation."""
