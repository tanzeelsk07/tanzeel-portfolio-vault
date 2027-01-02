"""Uvicorn entrypoint for ue5-gamedev-qa-framework."""

from __future__ import annotations

import uvicorn

from ue5_qa.api.app import create_app
from ue5_qa.config import load_settings

app = create_app()


def main() -> None:
    cfg = load_settings()
    uvicorn.run("ue5_qa.api.server:app", host=cfg.host, port=cfg.port, reload=False)


if __name__ == "__main__":
    main()
