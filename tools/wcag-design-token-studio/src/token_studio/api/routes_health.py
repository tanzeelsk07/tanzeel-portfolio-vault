"""Health and Prometheus OpenMetrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from ..config import Settings
from ..exporters.dtcg import load_preset_tokens
from ..metrics import METRICS
from ..schemas import HealthResponse
from .dependencies import get_app_settings

router = APIRouter(tags=["observability"])


@router.get("/health", response_model=HealthResponse)
def health(settings: Settings = Depends(get_app_settings)) -> HealthResponse:
    presets = load_preset_tokens(settings.presets_dir)
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.version,
        checks={
            "presets_loaded": len(presets),
            "color_spaces": ["srgb", "linear_rgb", "oklab", "oklch"],
            "cvd_modes": ["protanopia", "deuteranopia", "tritanopia", "achromatopsia"],
        },
    )


@router.get("/metrics")
def metrics() -> Response:
    return Response(content=METRICS.render_prometheus(), media_type="text/plain; version=0.0.4")
