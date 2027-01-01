"""Dependency providers for FastAPI routes."""

from __future__ import annotations

from ..config import Settings, get_settings


def get_app_settings() -> Settings:
    return get_settings()
