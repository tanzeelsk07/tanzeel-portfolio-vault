"""Health and Prometheus OpenMetrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from ..coding_eval import PRESET_SCHEMAS
from ..config import Settings
from ..generator import ALL_TAXONOMIES
from ..metrics import METRICS
from ..schemas import HealthResponse
from .dependencies import get_app_settings

router = APIRouter(tags=["observability"])


@router.get("/health", response_model=HealthResponse, summary="Service liveness and readiness check")
def health_check(settings: Settings = Depends(get_app_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.version,
        checks={
            "presets_loaded": len(PRESET_SCHEMAS),
            "taxonomies_registered": len(ALL_TAXONOMIES),
            "max_nest_depth": settings.max_nest_depth,
            "default_policy": settings.default_policy,
        },
    )


@router.get("/metrics", summary="Prometheus OpenMetrics scrape endpoint")
def metrics_endpoint() -> Response:
    return Response(content=METRICS.render_prometheus(), media_type="text/plain; version=0.0.4; charset=utf-8")
