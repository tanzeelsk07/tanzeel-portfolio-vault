"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

_REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    service_name: str = "ecommerce-ops-marketing-analytics"
    version: str = "3.0.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = Field(default=8006, ge=1, le=65535)
    log_level: str = "INFO"
    log_format: str = "json"
    db_path: Path = _REPO_ROOT / "artifacts" / "ecom_ops.db"
    policies_dir: Path = _REPO_ROOT / "policies"
    sql_dir: Path = _REPO_ROOT / "sql"
    cors_origins: tuple[str, ...] = ("*",)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw_origins = os.getenv("CORS_ORIGINS", "*")
    origins = tuple(x.strip() for x in raw_origins.split(",") if x.strip()) or ("*",)
    return Settings(
        service_name=os.getenv("SERVICE_NAME", "ecommerce-ops-marketing-analytics"),
        environment=os.getenv("APP_ENV", "development"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8006")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        log_format=os.getenv("LOG_FORMAT", "json").lower(),
        db_path=Path(os.getenv("DB_PATH", str(_REPO_ROOT / "artifacts" / "ecom_ops.db"))),
        policies_dir=Path(os.getenv("POLICIES_DIR", str(_REPO_ROOT / "policies"))),
        sql_dir=Path(os.getenv("SQL_DIR", str(_REPO_ROOT / "sql"))),
        cors_origins=origins,
    )
