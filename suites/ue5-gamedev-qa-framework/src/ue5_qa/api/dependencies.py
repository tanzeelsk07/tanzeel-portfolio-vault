"""FastAPI dependency providers for settings and Prometheus metrics."""

from __future__ import annotations

from fastapi import Request

from ue5_qa.config import Settings
from ue5_qa.metrics import MetricsRegistry


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_metrics(request: Request) -> MetricsRegistry:
    metrics: MetricsRegistry = request.app.state.metrics
    return metrics
