"""Healing, batch repair, and schema validation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..config import Settings
from ..pipeline import heal_document
from ..schema_healer import validate
from ..schemas import (
    BatchHealRequest,
    BatchHealResponse,
    HealRequest,
    HealResponse,
    ValidateRequest,
    ValidateResponse,
)
from .dependencies import get_app_settings

router = APIRouter(prefix="/v1", tags=["healing"])


@router.post("/heal", response_model=HealResponse, summary="Repair a single malformed LLM JSON payload")
def heal_single(
    req: HealRequest,
    settings: Settings = Depends(get_app_settings),
) -> HealResponse:
    return heal_document(
        req.raw,
        req.json_schema,
        policy=req.policy,
        include_diff=req.include_diff,
        include_patch=req.include_patch,
        max_depth=settings.max_nest_depth,
    )


@router.post("/heal/batch", response_model=BatchHealResponse, summary="Repair up to 5,000 payloads in one batch")
def heal_batch(
    req: BatchHealRequest,
    settings: Settings = Depends(get_app_settings),
) -> BatchHealResponse:
    results = [
        heal_document(
            raw,
            req.json_schema,
            policy=req.policy,
            include_diff=False,
            include_patch=True,
            max_depth=settings.max_nest_depth,
        )
        for raw in req.payloads
    ]
    total = len(results)
    valid = sum(1 for r in results if r.status == "valid")
    repaired = sum(1 for r in results if r.status == "repaired")
    unrecoverable = sum(1 for r in results if r.status == "unrecoverable")
    schema_invalid = sum(1 for r in results if r.status == "schema_invalid")
    avg_conf = round(sum(r.confidence for r in results) / max(1, total), 4)
    return BatchHealResponse(
        total=total,
        valid=valid,
        repaired=repaired,
        unrecoverable=unrecoverable,
        schema_invalid=schema_invalid,
        avg_confidence=avg_conf,
        results=results,
    )


@router.post("/validate", response_model=ValidateResponse, summary="Validate parsed JSON against Draft 2020-12 schema")
def validate_payload(req: ValidateRequest) -> ValidateResponse:
    errors = validate(req.data, req.json_schema)
    return ValidateResponse(valid=not errors, errors=errors)
