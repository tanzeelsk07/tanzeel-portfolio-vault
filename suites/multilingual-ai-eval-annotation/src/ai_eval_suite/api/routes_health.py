"""Health and Prometheus OpenMetrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from ..annotation import load_rubrics
from ..config import Settings
from ..metrics import METRICS
from ..schemas import HealthResponse
from ..storage import AnnotationStore
from .dependencies import get_app_settings, get_store

router = APIRouter(tags=["observability"])


@router.get("/health", response_model=HealthResponse)
def health(
    settings: Settings = Depends(get_app_settings),
    store: AnnotationStore = Depends(get_store),
) -> HealthResponse:
    rubrics = load_rubrics(settings.rubrics_dir)
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.version,
        checks={
            "rubrics_loaded": len(rubrics),
            "store_counts": store.stats(),
            "languages": ["en", "hi", "mr", "hinglish", "mr_en"],
        },
    )


@router.get("/metrics")
def metrics() -> Response:
    return Response(content=METRICS.render_prometheus(), media_type="text/plain; version=0.0.4")
