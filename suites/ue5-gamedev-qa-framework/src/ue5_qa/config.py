"""Runtime configuration loaded from environment variables with safe defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    service_name: str = "ue5-gamedev-qa-framework"
    version: str = "3.0.0"
    host: str = "0.0.0.0"
    port: int = 8007
    log_level: str = "INFO"
    log_format: str = "json"
    budget_60_ms: float = 16.67
    budget_120_ms: float = 8.33
    hitch_multiplier: float = 1.75
    uefn_memory_ceiling: int = 100_000
    max_upload_bytes: int = 12 * 1024 * 1024
    artifacts_dir: Path = Path("artifacts")


def load_settings() -> Settings:
    return Settings(
        service_name=os.getenv("SERVICE_NAME", "ue5-gamedev-qa-framework"),
        version=os.getenv("SERVICE_VERSION", "3.0.0"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8007")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        log_format=os.getenv("LOG_FORMAT", "json"),
        budget_60_ms=float(os.getenv("BUDGET_60_MS", "16.67")),
        budget_120_ms=float(os.getenv("BUDGET_120_MS", "8.33")),
        hitch_multiplier=float(os.getenv("HITCH_MULTIPLIER", "1.75")),
        uefn_memory_ceiling=int(os.getenv("UEFN_MEMORY_CEILING", "100000")),
        max_upload_bytes=int(os.getenv("MAX_UPLOAD_BYTES", str(12 * 1024 * 1024))),
        artifacts_dir=Path(os.getenv("ARTIFACTS_DIR", "artifacts")),
    )
