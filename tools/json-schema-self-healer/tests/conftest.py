"""Shared pytest fixtures for json-schema-self-healer tests."""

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

from json_healer.api.app import create_app  # noqa: E402
from json_healer.coding_eval import get_preset_schema  # noqa: E402
from json_healer.metrics import METRICS  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_metrics() -> None:
    METRICS.reset()


@pytest.fixture()
def client() -> TestClient:
    app = create_app()
    return TestClient(app)


@pytest.fixture()
def defect_schema() -> dict[str, object]:
    return get_preset_schema("defect_report")
