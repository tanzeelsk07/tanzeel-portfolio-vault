"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    service_name: str = "json-schema-self-healer"
    version: str = "3.0.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = Field(default=8002, ge=1, le=65535)
    log_level: str = "INFO"
    log_format: str = "json"
    artifacts_dir: Path = Path("artifacts")
    max_input_bytes: int = Field(default=2 * 1024 * 1024, ge=1024)
    max_nest_depth: int = Field(default=64, ge=4, le=256)
    cors_origins: tuple[str, ...] = ("*",)
    default_policy: str = "strict"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw_origins = os.getenv("CORS_ORIGINS", "*")
    origins = tuple(x.strip() for x in raw_origins.split(",") if x.strip()) or ("*",)
    return Settings(
        service_name=os.getenv("SERVICE_NAME", "json-schema-self-healer"),
        environment=os.getenv("APP_ENV", "development"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8002")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        log_format=os.getenv("LOG_FORMAT", "json").lower(),
        artifacts_dir=Path(os.getenv("ARTIFACTS_DIR", "artifacts")),
        max_input_bytes=int(os.getenv("MAX_INPUT_BYTES", str(2 * 1024 * 1024))),
        max_nest_depth=int(os.getenv("MAX_NEST_DEPTH", "64")),
        cors_origins=origins,
        default_policy=os.getenv("DEFAULT_POLICY", "strict"),
    )
