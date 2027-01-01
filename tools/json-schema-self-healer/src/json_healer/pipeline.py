"""End-to-end deterministic self-healing pipeline: lex -> parse -> schema heal -> validate -> RFC 6902 diff."""

from __future__ import annotations

import json
import time
from typing import Any

from .metrics import METRICS
from .parser import parse_tolerant
from .patch import generate_rfc6902_patch, unified_diff
from .schema_healer import heal_against_schema, validate
from .schemas import (
    HealingPolicy,
    HealResponse,
    RepairStepSchema,
    UnrecoverableDiagnosticSchema,
)


def _compute_confidence(
    ok: bool,
    unrecoverable: bool,
    steps: list[RepairStepSchema],
    schema_errors: list[str],
) -> float:
    if unrecoverable:
        return 0.0
    if not ok or schema_errors:
        base = 0.25 if not steps else sum(s.confidence for s in steps) / len(steps) * 0.4
        return round(max(0.0, min(0.49, base)), 4)
    if not steps:
        return 1.0
    # Combine confidences gently so a few high-confidence fixes stay high, while many low-confidence fixes decay.
    avg_conf = sum(s.confidence for s in steps) / len(steps)
    penalty = min(0.28, max(0, len(steps) - 1) * 0.025)
    return round(max(0.5, min(0.99, avg_conf - penalty)), 4)


def _renumber_steps(steps: list[RepairStepSchema]) -> list[RepairStepSchema]:
    return [
        RepairStepSchema(
            step=idx,
            stage=s.stage,
            kind=s.kind,
            path=s.path,
            message=s.message,
            confidence=s.confidence,
        )
        for idx, s in enumerate(steps, start=1)
    ]


def _try_raw_json_load(raw: str) -> tuple[bool, Any]:
    try:
        return True, json.loads(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        return False, None


def heal_document(
    raw: str,
    schema: dict[str, Any] | None = None,
    *,
    policy: HealingPolicy | str = HealingPolicy.STRICT,
    include_diff: bool = True,
    include_patch: bool = True,
    max_depth: int = 64,
    record_metrics: bool = True,
) -> HealResponse:
    """Repair malformed LLM JSON and validate against an optional Draft 2020-12 JSON Schema."""
    t0 = time.perf_counter()
    pol = policy if isinstance(policy, HealingPolicy) else HealingPolicy(policy)

    if not isinstance(raw, str):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        diag = UnrecoverableDiagnosticSchema(
            code="INVALID_INPUT_TYPE",
            severity="ERROR",
            line=1,
            column=1,
            message=f"Expected string payload, got {type(raw).__name__}.",
            recoverable=False,
        )
        if record_metrics:
            METRICS.record_heal(policy=pol.value, outcome="unrecoverable", repair_kinds=[])
        return HealResponse(
            ok=False,
            status="unrecoverable",
            policy=pol,
            confidence=0.0,
            repairs=[],
            trace=[],
            parse_error=diag.message,
            diagnostics=[diag],
            schema_errors=[],
            parsed=None,
            repaired_text="",
            diff="",
            patch=[],
            processing_ms=round(elapsed_ms, 3),
        )

    outcome = parse_tolerant(raw, max_depth=max_depth)
    all_steps: list[RepairStepSchema] = list(outcome.steps)
    diagnostics: list[UnrecoverableDiagnosticSchema] = list(outcome.diagnostics)

    if not outcome.ok or outcome.unrecoverable:
        numbered = _renumber_steps(all_steps)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if record_metrics:
            METRICS.record_heal(
                policy=pol.value,
                outcome="unrecoverable",
                repair_kinds=[s.kind for s in numbered],
            )
        return HealResponse(
            ok=False,
            status="unrecoverable",
            policy=pol,
            confidence=0.0,
            repairs=[s.kind for s in numbered],
            trace=numbered,
            parse_error=outcome.error_message or "Unrecoverable syntax error.",
            diagnostics=diagnostics,
            schema_errors=[],
            parsed=None,
            repaired_text="",
            diff="",
            patch=[],
            processing_ms=round(elapsed_ms, 3),
        )

    parsed_before_schema = outcome.value
    final_value = parsed_before_schema
    if schema is not None:
        final_value, schema_steps = heal_against_schema(parsed_before_schema, schema, policy=pol)
        all_steps.extend(schema_steps)
        schema_errors = validate(final_value, schema)
    else:
        schema_errors = []

    numbered = _renumber_steps(all_steps)
    repair_kinds = [s.kind for s in numbered]
    ok = len(schema_errors) == 0

    if not ok:
        status = "schema_invalid"
    elif repair_kinds:
        status = "repaired"
    else:
        status = "valid"

    pretty = json.dumps(final_value, indent=2, ensure_ascii=False, allow_nan=False)

    patch_ops: list[dict[str, Any]] = []
    if include_patch:
        raw_ok, raw_obj = _try_raw_json_load(raw)
        source_obj = raw_obj if raw_ok else parsed_before_schema
        patch_ops = generate_rfc6902_patch(source_obj, final_value)

    diff_text = unified_diff(raw, pretty + "\n") if include_diff else ""
    confidence = _compute_confidence(ok=ok, unrecoverable=False, steps=numbered, schema_errors=schema_errors)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if record_metrics:
        METRICS.record_heal(policy=pol.value, outcome=status, repair_kinds=repair_kinds)

    return HealResponse(
        ok=ok,
        status=status,
        policy=pol,
        confidence=confidence,
        repairs=repair_kinds,
        trace=numbered,
        parse_error=None,
        diagnostics=diagnostics,
        schema_errors=schema_errors,
        parsed=final_value,
        repaired_text=pretty,
        diff=diff_text,
        patch=patch_ops,
        processing_ms=round(elapsed_ms, 3),
    )
