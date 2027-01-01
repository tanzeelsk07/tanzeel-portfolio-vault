"""FastAPI application factory wiring routes, error handlers, CORS, and static workbench."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from ..config import Settings, get_settings
from ..exceptions import ReconcilerError
from ..logging_config import configure_logging, get_request_id
from ..storage.sqlite_ledger import SqliteLedger
from .middleware import ObservabilityMiddleware, PayloadLimitMiddleware
from .routes_analytics import router as analytics_router
from .routes_anomalies import router as anomalies_router
from .routes_health import router as health_router
from .routes_parsers import router as parsers_router
from .routes_reconcile import router as reconcile_router
from .routes_reports import router as reports_router


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the upi-expense-reconciler FastAPI application."""
    cfg = settings or get_settings()
    configure_logging(level=cfg.log_level, fmt=cfg.log_format, service_name=cfg.service_name)

    app = FastAPI(
        title="UPI Expense & Settlement Reconciler API",
        version=cfg.version,
        description=(
            "Production REST API for multi-bank Indian UPI statement ingestion, "
            "data-quality profiling, six-stage reconciliation, anomaly risk scoring, "
            "SQLite transactional ledger storage, and DuckDB warehouse analytics."
        ),
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.state.settings = cfg
    app.state.ledger = SqliteLedger(cfg.ledger_db_path)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(PayloadLimitMiddleware, max_bytes=cfg.max_upload_bytes)
    app.add_middleware(ObservabilityMiddleware)

    @app.exception_handler(ReconcilerError)
    async def handle_reconciler_error(_: Request, exc: ReconcilerError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "request_id": get_request_id(),
            },
        )

    app.include_router(health_router)
    app.include_router(parsers_router)
    app.include_router(reconcile_router)
    app.include_router(anomalies_router)
    app.include_router(analytics_router)
    app.include_router(reports_router)

    # Optionally serve the static workbench under /ui when running in API container
    web_dir = Path(__file__).resolve().parents[3] / "web"
    if web_dir.is_dir():
        app.mount("/web", StaticFiles(directory=str(web_dir)), name="web")

    return app
