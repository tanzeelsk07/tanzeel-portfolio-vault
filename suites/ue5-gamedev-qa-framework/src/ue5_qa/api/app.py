"""FastAPI application factory for ue5-gamedev-qa-framework."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ue5_qa.api.middleware import ObservabilityMiddleware
from ue5_qa.api.routes_health import router as health_router
from ue5_qa.api.routes_qa import router as qa_router
from ue5_qa.config import Settings, load_settings
from ue5_qa.logging_config import configure_logging
from ue5_qa.metrics import MetricsRegistry


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or load_settings()
    configure_logging(level=cfg.log_level, log_format=cfg.log_format)

    app = FastAPI(
        title="UE5 & UEFN GameDev QA Framework API",
        version=cfg.version,
        description=(
            "Unreal Insights frame-time telemetry analysis (1%/0.1% lows, bottlenecks, hitches), "
            "build regression CI gates, UEFN 100K memory/audio audits, and C++/Verse static rubric grading."
        ),
    )
    metrics = MetricsRegistry()
    app.state.settings = cfg
    app.state.metrics = metrics
    app.state.started_at = time.monotonic()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(ObservabilityMiddleware, metrics=metrics)

    app.include_router(health_router)
    app.include_router(qa_router)

    root_dir = Path(__file__).resolve().parents[3]
    web_dir = root_dir / "web"
    index_file = root_dir / "index.html"
    if web_dir.is_dir():
        app.mount("/web", StaticFiles(directory=str(web_dir)), name="web")
    if index_file.is_file():
        @app.get("/", include_in_schema=False)
        def serve_workbench() -> FileResponse:
            return FileResponse(str(index_file))

    return app
