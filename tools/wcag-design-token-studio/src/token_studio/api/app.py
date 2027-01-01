"""FastAPI application factory for wcag-design-token-studio."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..config import Settings, get_settings
from ..exceptions import TokenStudioError
from ..logging_config import configure_logging, get_request_id
from .middleware import ObservabilityMiddleware
from .routes_color import router as color_router
from .routes_exports import router as exports_router
from .routes_health import router as health_router
from .routes_ux import router as ux_router


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    configure_logging(level=cfg.log_level, fmt=cfg.log_format, service_name=cfg.service_name)

    app = FastAPI(
        title="WCAG Design Token Studio API",
        version=cfg.version,
        description=(
            "Color-science engine providing WCAG 2.1 contrast auditing, APCA Lc perceptual "
            "contrast, OKLCH auto-remediation, Brettel/Vienot CVD simulation, UX component "
            "accessibility validation, and W3C DTCG multi-target exporters."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(ObservabilityMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(TokenStudioError)
    async def domain_error_handler(_: Request, exc: TokenStudioError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "request_id": get_request_id(),
            },
        )

    app.include_router(health_router)
    app.include_router(color_router)
    app.include_router(exports_router)
    app.include_router(ux_router)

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
