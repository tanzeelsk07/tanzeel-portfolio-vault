"""Shared pytest fixtures for multilingual-ai-eval-annotation."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_eval_suite.api.app import create_app
from ai_eval_suite.config import Settings
from ai_eval_suite.metrics import METRICS

RUBRICS_DIR = Path(__file__).resolve().parents[1] / "rubrics"


@pytest.fixture(autouse=True)
def reset_metrics() -> None:
    METRICS.reset()


@pytest.fixture
def api_client(tmp_path: Path) -> TestClient:
    cfg = Settings(db_path=tmp_path / "test_eval.db", rubrics_dir=RUBRICS_DIR)
    return TestClient(create_app(cfg))
