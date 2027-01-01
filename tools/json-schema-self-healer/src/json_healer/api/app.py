"""FastAPI application factory with OpenAPI 3.1 metadata, CORS, error mapping, and static UI mount."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..config import Settings, get_settings
from ..exceptions import HealerError
from ..logging_config import configure_logging, get_request_id
from .middleware import ObservabilityMiddleware
from .routes_eval import router as eval_router
from .routes_heal import router as heal_router
from .routes_health import router as health_router
from .routes_presets import router as presets_router

_REPO_ROOT = Path(__file__).resolve().parents[3]


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    configure_logging(level=cfg.log_level, fmt=cfg.log_format, service_name=cfg.service_name)

    app = FastAPI(
        title="json-schema-self-healer API",
        version=cfg.version,
        description=(
            "Deterministic fault-tolerant LLM JSON lexer, recursive-descent parser, "
            "JSON Schema Draft 2020-12 healer, RFC 6902 patch emitter, and coding-AI "
            "tool-call pass@k evaluator."
        ),
        contact={"name": "json-schema-self-healer maintainers"},
        license_info={"name": "MIT"},
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(ObservabilityMiddleware, max_body_bytes=max(cfg.max_input_bytes * 4, 4 * 1024 * 1024))

    @app.exception_handler(HealerError)
    async def _handle_healer_error(_request: Request, exc: HealerError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "error_code": exc.error_code,
                "detail": exc.message,
                "request_id": get_request_id(),
            },
        )

    app.include_router(health_router)
    app.include_router(heal_router)
    app.include_router(eval_router)
    app.include_router(presets_router)

    web_dir = _REPO_ROOT / "web"
    index_html = _REPO_ROOT / "index.html"
    if web_dir.is_dir():
        app.mount("/web", StaticFiles(directory=str(web_dir)), name="web")
    if index_html.is_file():

        @app.get("/", include_in_schema=False)
        async def serve_workbench() -> FileResponse:
            return FileResponse(str(index_html))

    return app
