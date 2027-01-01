"""FastAPI application factory for ecommerce-ops-marketing-analytics."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..config import Settings, get_settings
from ..exceptions import EcomOpsError
from ..logging_config import configure_logging, get_request_id
from ..warehouse import OpsWarehouse
from .middleware import ObservabilityMiddleware
from .routes_health import router as health_router
from .routes_marketing import router as marketing_router
from .routes_support import router as support_router


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    configure_logging(level=cfg.log_level, fmt=cfg.log_format, service_name=cfg.service_name)

    app = FastAPI(
        title="E-Commerce Ops & Marketing Analytics API",
        version=cfg.version,
        description=(
            "Customer support intent/SLA triage, Indian Consumer Rights refund & copy compliance, "
            "DuckDB/SQLite warehouse, 5-model multi-touch attribution, and frequentist+Bayesian A/B testing."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.warehouse = OpsWarehouse(cfg.db_path, sql_dir=cfg.sql_dir)

    app.add_middleware(ObservabilityMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(EcomOpsError)
    async def domain_error_handler(_: Request, exc: EcomOpsError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "request_id": get_request_id(),
            },
        )

    app.include_router(health_router)
    app.include_router(support_router)
    app.include_router(marketing_router)

    repo_root = Path(__file__).resolve().parents[3]
    web_dir = repo_root / "web"
    index_file = repo_root / "index.html"
    if web_dir.is_dir():
        app.mount("/web", StaticFiles(directory=str(web_dir)), name="web")
    if index_file.is_file():

        @app.get("/", include_in_schema=False)
        def serve_index() -> FileResponse:
            return FileResponse(index_file)

    return app
