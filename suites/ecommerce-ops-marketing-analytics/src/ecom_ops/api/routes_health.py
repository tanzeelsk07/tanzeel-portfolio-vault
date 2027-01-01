"""Health and Prometheus OpenMetrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from ..config import Settings
from ..metrics import METRICS
from ..schemas import HealthResponse
from ..warehouse import OpsWarehouse
from .dependencies import get_app_settings, get_warehouse

router = APIRouter(tags=["observability"])


@router.get("/health", response_model=HealthResponse)
def health(
    settings: Settings = Depends(get_app_settings),
    wh: OpsWarehouse = Depends(get_warehouse),
) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.version,
        checks={
            "warehouse_counts": wh.stats(),
            "duckdb_models": ["cohort_retention", "rfm_segmentation", "unit_economics", "multi_touch_attribution"],
            "attribution_models": ["first_touch", "last_touch", "linear", "time_decay", "position_based"],
        },
    )


@router.get("/metrics")
def metrics() -> Response:
    return Response(content=METRICS.render_prometheus(), media_type="text/plain; version=0.0.4")
