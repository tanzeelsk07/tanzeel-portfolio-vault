"""Policy pack inspection, DSL validation, audit history, and trend endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from ..policies import PolicyEngine, validate_policy_pack_dict
from ..schemas import (
    AuditHistoryItem,
    ComplianceTrendPoint,
    PolicyPackDef,
    PolicyValidateRequest,
)
from ..storage import AuditStore
from .dependencies import get_audit_store, get_policy_engine

router = APIRouter(prefix="/v1", tags=["policies-and-history"])


@router.get("/policies", summary="List loaded YAML/JSON policy packs")
def list_policies(engine: PolicyEngine = Depends(get_policy_engine)) -> list[dict[str, Any]]:
    return [
        {
            "pack_id": p.pack_id,
            "name": p.name,
            "version": p.version,
            "jurisdiction": p.jurisdiction,
            "description": p.description,
            "rule_count": len(p.rules),
        }
        for p in engine.list_packs()
    ]


@router.get("/policies/{pack_id}", response_model=PolicyPackDef, summary="Inspect a policy pack definition")
def get_policy_detail(
    pack_id: str,
    engine: PolicyEngine = Depends(get_policy_engine),
) -> PolicyPackDef:
    return engine.get_pack(pack_id)


@router.post("/policies/validate", response_model=PolicyPackDef, summary="Validate a custom policy pack payload")
def validate_policy(req: PolicyValidateRequest) -> PolicyPackDef:
    return validate_policy_pack_dict(req.pack)


@router.get("/history", response_model=list[AuditHistoryItem], summary="Query persisted audit runs from SQLite")
def get_history(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    language: str | None = Query(default=None),
    status: str | None = Query(default=None),
    store: AuditStore = Depends(get_audit_store),
) -> list[AuditHistoryItem]:
    return store.list_history(limit=limit, offset=offset, language=language, status=status)


@router.get("/trends", response_model=list[ComplianceTrendPoint], summary="Query daily compliance trends from SQLite view")
def get_trends(
    days: int = Query(default=30, ge=1, le=365),
    store: AuditStore = Depends(get_audit_store),
) -> list[ComplianceTrendPoint]:
    return store.get_trends(days=days)
