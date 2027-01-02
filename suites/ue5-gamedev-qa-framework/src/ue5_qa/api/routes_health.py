"""Health check and Prometheus metrics routes."""

from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from ue5_qa.api.dependencies import get_metrics, get_settings
from ue5_qa.config import Settings
from ue5_qa.metrics import MetricsRegistry
from ue5_qa.schemas import HealthResponse

router = APIRouter(tags=["observability"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request, settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    started: float = request.app.state.started_at
    return HealthResponse(
        service=settings.service_name,
        version=settings.version,
        uptime_seconds=round(max(0.0, time.monotonic() - started), 3),
    )


@router.get("/metrics")
def metrics(registry: Annotated[MetricsRegistry, Depends(get_metrics)]) -> Response:
    return Response(content=registry.render_prometheus(), media_type="text/plain; version=0.0.4")
