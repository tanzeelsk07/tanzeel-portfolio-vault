"""Request ID, structured access logging, and Prometheus latency middleware."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from ue5_qa.metrics import MetricsRegistry

logger = logging.getLogger("ue5_qa.access")


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Attaches X-Request-ID and records structured request logs and metrics."""

    def __init__(self, app: ASGIApp, metrics: MetricsRegistry) -> None:
        super().__init__(app)
        self._metrics = metrics

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000.0
        response.headers["X-Request-ID"] = req_id
        self._metrics.record_request(request.method, request.url.path, response.status_code, duration_ms)
        logger.info(
            "http_request method=%s path=%s status=%d duration_ms=%.2f",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            extra={"request_id": req_id},
        )
        return response
