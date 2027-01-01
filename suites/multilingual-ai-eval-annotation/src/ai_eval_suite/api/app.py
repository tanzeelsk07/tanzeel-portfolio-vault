"""FastAPI application factory for multilingual-ai-eval-annotation."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..config import Settings, get_settings
from ..exceptions import EvalSuiteError
from ..logging_config import configure_logging, get_request_id
from ..storage import AnnotationStore
from .middleware import ObservabilityMiddleware
from .routes_annotations import router as annotations_router
from .routes_eval import router as eval_router
from .routes_health import router as health_router


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    configure_logging(level=cfg.log_level, fmt=cfg.log_format, service_name=cfg.service_name)

    app = FastAPI(
        title="Multilingual AI Evaluation & Annotation Suite API",
        version=cfg.version,
        description=(
            "RLHF rubric scoring, Elo & Bradley-Terry pairwise leaderboard, pure-Python "
            "IAA (Cohen/Fleiss/Krippendorff), AST + sandboxed Coding-AI grader, and "
            "English/Hindi/Marathi multilingual NLP auditing."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.store = AnnotationStore(cfg.db_path)

    app.add_middleware(ObservabilityMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(EvalSuiteError)
    async def domain_error_handler(_: Request, exc: EvalSuiteError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "request_id": get_request_id(),
            },
        )

    app.include_router(health_router)
    app.include_router(annotations_router)
    app.include_router(eval_router)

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
