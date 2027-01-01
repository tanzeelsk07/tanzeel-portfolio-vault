"""FastAPI application factory with OpenAPI 3.1 metadata, CORS, SQLite store, and static UI mount."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..config import Settings, get_settings
from ..exceptions import AuditorError
from ..logging_config import configure_logging, get_request_id
from ..policies import PolicyEngine
from ..storage import AuditStore
from .middleware import ObservabilityMiddleware
from .routes_audit import router as audit_router
from .routes_health import router as health_router
from .routes_policies import router as policies_router

_REPO_ROOT = Path(__file__).resolve().parents[3]


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    configure_logging(level=cfg.log_level, fmt=cfg.log_format, service_name=cfg.service_name)

    app = FastAPI(
        title="rag-citation-policy-auditor API",
        version=cfg.version,
        description=(
            "Multilingual (EN/HI/MR/Hinglish) RAG citation grounding engine, "
            "Legal & Consumer Rights Policy DSL, and SQLite compliance audit platform."
        ),
        contact={"name": "rag-citation-policy-auditor maintainers"},
        license_info={"name": "MIT"},
    )

    app.state.settings = cfg
    app.state.policy_engine = PolicyEngine(cfg.policies_dir)
    app.state.audit_store = AuditStore(cfg.sqlite_path, cfg.migrations_dir)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(ObservabilityMiddleware, max_body_bytes=8 * 1024 * 1024)

    @app.exception_handler(AuditorError)
    async def _handle_auditor_error(_request: Request, exc: AuditorError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "error_code": exc.error_code,
                "detail": exc.message,
                "request_id": get_request_id(),
            },
        )

    app.include_router(health_router)
    app.include_router(audit_router)
    app.include_router(policies_router)

    web_dir = _REPO_ROOT / "web"
    index_html = _REPO_ROOT / "index.html"
    if web_dir.is_dir():
        app.mount("/web", StaticFiles(directory=str(web_dir)), name="web")
    if index_html.is_file():

        @app.get("/", include_in_schema=False)
        async def serve_audit_viewer() -> FileResponse:
            return FileResponse(str(index_html))

    return app
