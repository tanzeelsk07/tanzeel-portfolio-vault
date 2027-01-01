"""Backward-compatible functional facade delegating to the unified pipeline."""

from __future__ import annotations

from typing import Any

from .parser import parse_tolerant
from .pipeline import heal_document
from .schema_healer import validate
from .schemas import HealingPolicy


def repair_json_text(raw: str) -> tuple[str, list[str]]:
    """Repair malformed JSON text and return serialized JSON plus repair step kinds."""
    res = heal_document(raw, None, policy=HealingPolicy.STRICT, include_diff=False, include_patch=False)
    if res.status == "unrecoverable":
        return raw, res.repairs
    return res.repaired_text, res.repairs


def validate_schema(data: Any, schema: dict[str, Any]) -> list[str]:
    """Validate parsed data against a Draft 2020-12 JSON Schema subset."""
    return validate(data, schema)


def heal_and_validate(
    raw: str,
    schema: dict[str, Any] | None = None,
    *,
    policy: HealingPolicy | str = HealingPolicy.STRICT,
) -> dict[str, Any]:
    """Legacy dictionary contract for healing and validating LLM JSON payloads."""
    res = heal_document(raw, schema, policy=policy, include_diff=True, include_patch=True)
    if res.status == "unrecoverable":
        return {
            "ok": False,
            "status": res.status,
            "policy": res.policy.value,
            "confidence": res.confidence,
            "repairs": res.repairs,
            "trace": [s.model_dump() for s in res.trace],
            "parse_error": res.parse_error,
            "diagnostics": [d.model_dump() for d in res.diagnostics],
            "schema_errors": [],
            "parsed": None,
            "repaired_text": res.repaired_text,
            "diff": res.diff,
            "patch": res.patch,
        }
    return {
        "ok": res.ok,
        "status": res.status,
        "policy": res.policy.value,
        "confidence": res.confidence,
        "repairs": res.repairs,
        "trace": [s.model_dump() for s in res.trace],
        "parse_error": res.parse_error,
        "diagnostics": [d.model_dump() for d in res.diagnostics],
        "schema_errors": res.schema_errors,
        "parsed": res.parsed,
        "repaired_text": res.repaired_text,
        "diff": res.diff,
        "patch": res.patch,
    }


__all__ = ["heal_and_validate", "parse_tolerant", "repair_json_text", "validate_schema"]
