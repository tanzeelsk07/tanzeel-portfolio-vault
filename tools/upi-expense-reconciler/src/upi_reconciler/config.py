"""Typed runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    """Application settings shared by CLI, API, and background jobs."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    service_name: str = Field(default="upi-expense-reconciler")
    version: str = Field(default="3.0.0")
    environment: str = Field(default="development")
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8001, ge=1, le=65535)
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="json")
    artifacts_dir: Path = Field(default=Path("artifacts"))
    ledger_db_path: Path = Field(default=Path("artifacts/ledger.sqlite3"))
    max_upload_bytes: int = Field(default=25 * 1024 * 1024, ge=1024)
    cors_origins: tuple[str, ...] = Field(default=("*",))
    duplicate_window_minutes: int = Field(default=30, ge=1, le=1440)
    fuzzy_window_minutes: int = Field(default=120, ge=1, le=10080)
    rounding_tolerance_inr: float = Field(default=0.05, ge=0.0, le=5.0)
    high_value_threshold_inr: float = Field(default=10_000.0, ge=100.0)
    settlement_sla_hours: float = Field(default=48.0, ge=1.0, le=720.0)
    split_max_legs: int = Field(default=4, ge=2, le=6)
    api_page_max_limit: int = Field(default=1000, ge=1, le=5000)


def _split_origins(raw: str) -> tuple[str, ...]:
    items = tuple(part.strip() for part in raw.split(",") if part.strip())
    return items or ("*",)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings sourced from process environment."""
    artifacts = Path(os.getenv("ARTIFACTS_DIR", "artifacts"))
    default_db = artifacts / "ledger.sqlite3"
    return Settings(
        service_name=os.getenv("SERVICE_NAME", "upi-expense-reconciler"),
        environment=os.getenv("APP_ENV", "development"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8001")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        log_format=os.getenv("LOG_FORMAT", "json").lower(),
        artifacts_dir=artifacts,
        ledger_db_path=Path(os.getenv("LEDGER_DB_PATH", str(default_db))),
        max_upload_bytes=int(os.getenv("MAX_UPLOAD_BYTES", str(25 * 1024 * 1024))),
        cors_origins=_split_origins(os.getenv("CORS_ORIGINS", "*")),
        duplicate_window_minutes=int(os.getenv("DUPLICATE_WINDOW_MINUTES", "30")),
        fuzzy_window_minutes=int(os.getenv("FUZZY_WINDOW_MINUTES", "120")),
        rounding_tolerance_inr=float(os.getenv("ROUNDING_TOLERANCE_INR", "0.05")),
        high_value_threshold_inr=float(os.getenv("HIGH_VALUE_THRESHOLD_INR", "10000.0")),
        settlement_sla_hours=float(os.getenv("SETTLEMENT_SLA_HOURS", "48.0")),
        split_max_legs=int(os.getenv("SPLIT_MAX_LEGS", "4")),
    )
