"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

_REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    service_name: str = "wcag-design-token-studio"
    version: str = "3.0.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = Field(default=8004, ge=1, le=65535)
    log_level: str = "INFO"
    log_format: str = "json"
    presets_dir: Path = _REPO_ROOT / "presets"
    cors_origins: tuple[str, ...] = ("*",)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw_origins = os.getenv("CORS_ORIGINS", "*")
    origins = tuple(x.strip() for x in raw_origins.split(",") if x.strip()) or ("*",)
    return Settings(
        service_name=os.getenv("SERVICE_NAME", "wcag-design-token-studio"),
        environment=os.getenv("APP_ENV", "development"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8004")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        log_format=os.getenv("LOG_FORMAT", "json").lower(),
        presets_dir=Path(os.getenv("PRESETS_DIR", str(_REPO_ROOT / "presets"))),
        cors_origins=origins,
    )
