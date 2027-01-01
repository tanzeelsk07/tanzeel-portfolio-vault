"""Dependency providers for FastAPI routes."""

from __future__ import annotations

from fastapi import Request

from ..config import Settings, get_settings
from ..storage import AnnotationStore


def get_app_settings() -> Settings:
    return get_settings()


def get_store(request: Request) -> AnnotationStore:
    store: AnnotationStore = request.app.state.store
    return store
