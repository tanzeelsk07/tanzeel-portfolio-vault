"""FastAPI dependency providers for settings, policy engine, and SQLite audit store."""

from __future__ import annotations

from fastapi import Request

from ..config import Settings, get_settings
from ..policies import PolicyEngine
from ..storage import AuditStore


def get_app_settings() -> Settings:
    return get_settings()


def get_policy_engine(request: Request) -> PolicyEngine:
    engine: PolicyEngine = request.app.state.policy_engine
    return engine


def get_audit_store(request: Request) -> AuditStore:
    store: AuditStore = request.app.state.audit_store
    return store
