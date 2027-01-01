"""Health and Prometheus OpenMetrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from ..config import Settings
from ..metrics import METRICS
from ..policies import PolicyEngine
from ..schemas import HealthResponse
from ..storage import AuditStore
from .dependencies import get_app_settings, get_audit_store, get_policy_engine

router = APIRouter(tags=["observability"])


@router.get("/health", response_model=HealthResponse, summary="Liveness and readiness check")
def health_check(
    settings: Settings = Depends(get_app_settings),
    engine: PolicyEngine = Depends(get_policy_engine),
    store: AuditStore = Depends(get_audit_store),
) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.version,
        checks={
            "policy_packs_loaded": len(engine.list_packs()),
            "total_rules": sum(len(p.rules) for p in engine.list_packs()),
            "persisted_audits": store.count_runs(),
            "sqlite_path": str(settings.sqlite_path),
        },
    )


@router.get("/metrics", summary="Prometheus OpenMetrics scrape endpoint")
def metrics_endpoint() -> Response:
    return Response(content=METRICS.render_prometheus(), media_type="text/plain; version=0.0.4; charset=utf-8")
