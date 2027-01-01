"""Uvicorn entrypoint for the upi-expense-reconciler FastAPI service."""

from __future__ import annotations

import uvicorn

from ..config import get_settings
from .app import create_app


def run_server(*, host: str | None = None, port: int | None = None) -> None:
    cfg = get_settings()
    uvicorn.run(
        create_app(cfg),
        host=host or cfg.host,
        port=port or cfg.port,
        log_config=None,
    )


if __name__ == "__main__":
    run_server()
