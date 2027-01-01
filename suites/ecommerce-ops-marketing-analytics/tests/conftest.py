"""Shared pytest fixtures for ecommerce-ops-marketing-analytics."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ecom_ops.api.app import create_app
from ecom_ops.config import Settings
from ecom_ops.metrics import METRICS

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def reset_metrics() -> None:
    METRICS.reset()


@pytest.fixture
def api_client(tmp_path: Path) -> TestClient:
    cfg = Settings(
        db_path=tmp_path / "test_ops.db",
        policies_dir=ROOT / "policies",
        sql_dir=ROOT / "sql",
    )
    return TestClient(create_app(cfg))
