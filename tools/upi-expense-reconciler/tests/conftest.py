"""Shared pytest fixtures for upi-expense-reconciler test suites."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from upi_reconciler.api.app import create_app
from upi_reconciler.config import Settings
from upi_reconciler.metrics import METRICS
from upi_reconciler.storage.sqlite_ledger import SqliteLedger

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture()
def data_dir() -> Path:
    return DATA_DIR


@pytest.fixture()
def tmp_ledger(tmp_path: Path) -> SqliteLedger:
    return SqliteLedger(tmp_path / "ledger.sqlite3")


@pytest.fixture()
def api_client(tmp_path: Path) -> TestClient:
    METRICS.reset()
    cfg = Settings(
        service_name="upi-expense-reconciler",
        environment="test",
        artifacts_dir=tmp_path,
        ledger_db_path=tmp_path / "api_ledger.sqlite3",
        max_upload_bytes=1024 * 512,
        log_format="json",
    )
    app = create_app(cfg)
    return TestClient(app)
