"""ASGI entrypoint for uvicorn/gunicorn on port 8005."""

from __future__ import annotations

import uvicorn

from ..config import get_settings
from .app import create_app

app = create_app()


def run() -> None:
    cfg = get_settings()
    uvicorn.run(app, host=cfg.host, port=cfg.port, log_config=None)


if __name__ == "__main__":
    run()
