"""Shared pytest fixtures for rag-citation-policy-auditor."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rag_auditor.api.app import create_app  # noqa: E402
from rag_auditor.config import Settings  # noqa: E402
from rag_auditor.metrics import METRICS  # noqa: E402
from rag_auditor.policies import PolicyEngine  # noqa: E402
from rag_auditor.storage import AuditStore  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_metrics() -> None:
    METRICS.reset()


@pytest.fixture()
def tmp_settings(tmp_path: Path) -> Settings:
    return Settings(
        sqlite_path=tmp_path / "test_audit.db",
        policies_dir=ROOT / "policies",
        migrations_dir=ROOT / "migrations",
    )


@pytest.fixture()
def client(tmp_settings: Settings) -> TestClient:
    return TestClient(create_app(tmp_settings))


@pytest.fixture()
def policy_engine() -> PolicyEngine:
    return PolicyEngine(ROOT / "policies")


@pytest.fixture()
def audit_store(tmp_settings: Settings) -> AuditStore:
    return AuditStore(tmp_settings.sqlite_path, tmp_settings.migrations_dir)
