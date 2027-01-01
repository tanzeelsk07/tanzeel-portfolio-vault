"""Health, readiness, and Prometheus metrics routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from fastapi.responses import JSONResponse, PlainTextResponse

from ..config import Settings
from ..metrics import METRICS
from ..schemas import HealthResponse
from ..storage.sqlite_ledger import SqliteLedger
from .dependencies import get_app_settings, get_ledger

router = APIRouter(tags=["Observability"])


@router.get("/health", response_model=HealthResponse, summary="Liveness & SQLite health check")
def health(
    settings: Settings = Depends(get_app_settings),
    ledger: SqliteLedger = Depends(get_ledger),
) -> Response:
    db_ok = ledger.ping()
    payload = HealthResponse(
        status="ok" if db_ok else "degraded",
        service=settings.service_name,
        version=settings.version,
        checks={"sqlite_ledger": "ok" if db_ok else "error", "environment": settings.environment},
    )
    return JSONResponse(status_code=200 if db_ok else 503, content=payload.model_dump())


@router.get("/metrics", response_class=PlainTextResponse, summary="Prometheus OpenMetrics exposition")
def metrics() -> PlainTextResponse:
    return PlainTextResponse(content=METRICS.render_prometheus(), media_type="text/plain; version=0.0.4")
