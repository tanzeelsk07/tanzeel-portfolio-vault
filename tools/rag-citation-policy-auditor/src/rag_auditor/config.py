"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

_REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    service_name: str = "rag-citation-policy-auditor"
    version: str = "3.0.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = Field(default=8003, ge=1, le=65535)
    log_level: str = "INFO"
    log_format: str = "json"
    sqlite_path: Path = _REPO_ROOT / "artifacts" / "audit_store.db"
    policies_dir: Path = _REPO_ROOT / "policies"
    migrations_dir: Path = _REPO_ROOT / "migrations"
    max_text_chars: int = Field(default=250_000, ge=1000)
    default_overlap_threshold: float = Field(default=0.45, ge=0.0, le=1.0)
    cors_origins: tuple[str, ...] = ("*",)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw_origins = os.getenv("CORS_ORIGINS", "*")
    origins = tuple(x.strip() for x in raw_origins.split(",") if x.strip()) or ("*",)
    return Settings(
        service_name=os.getenv("SERVICE_NAME", "rag-citation-policy-auditor"),
        environment=os.getenv("APP_ENV", "development"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8003")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        log_format=os.getenv("LOG_FORMAT", "json").lower(),
        sqlite_path=Path(os.getenv("SQLITE_PATH", str(_REPO_ROOT / "artifacts" / "audit_store.db"))),
        policies_dir=Path(os.getenv("POLICIES_DIR", str(_REPO_ROOT / "policies"))),
        migrations_dir=Path(os.getenv("MIGRATIONS_DIR", str(_REPO_ROOT / "migrations"))),
        max_text_chars=int(os.getenv("MAX_TEXT_CHARS", "250000")),
        default_overlap_threshold=float(os.getenv("DEFAULT_OVERLAP_THRESHOLD", "0.45")),
        cors_origins=origins,
    )
