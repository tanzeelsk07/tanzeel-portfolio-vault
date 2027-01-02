"""Shared pytest fixtures for ue5_qa test suite."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ue5_qa.api.app import create_app
from ue5_qa.config import Settings


@pytest.fixture
def client() -> TestClient:
    app = create_app(Settings(log_level="WARNING", log_format="text"))
    return TestClient(app)
