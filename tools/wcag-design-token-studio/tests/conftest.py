"""Shared pytest fixtures for wcag-design-token-studio tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from token_studio.api.app import create_app
from token_studio.metrics import METRICS


@pytest.fixture(autouse=True)
def reset_metrics() -> None:
    METRICS.reset()


@pytest.fixture
def api_client() -> TestClient:
    return TestClient(create_app())


@pytest.fixture
def obsidian_tokens() -> dict[str, str]:
    return {
        "abyss": "#06090e",
        "panel": "#0c131d",
        "ivory": "#f6f1e7",
        "stone": "#a8b2c2",
        "brass": "#e8b86d",
        "ember": "#ff6b35",
        "cyan": "#5ce1e6",
    }
