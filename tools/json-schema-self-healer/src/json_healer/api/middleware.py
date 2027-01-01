"""HTTP middleware for correlation IDs, structured JSON access logs, payload caps, and metrics."""

from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from ..logging_config import get_logger, set_request_id
from ..metrics import METRICS

_logger = get_logger("http")


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Attach X-Request-ID, enforce max Content-Length, record metrics, and emit JSON logs."""

    def __init__(self, app: ASGIApp, *, max_body_bytes: int = 8 * 1024 * 1024) -> None:
        super().__init__(app)
        self.max_body_bytes = max_body_bytes

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        set_request_id(req_id)

        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > self.max_body_bytes:
                    METRICS.record_http(request.method, request.url.path, 413, 0.0)
                    return JSONResponse(
                        status_code=413,
                        content={
                            "error_code": "PAYLOAD_TOO_LARGE",
                            "detail": f"Request body exceeds limit of {self.max_body_bytes} bytes.",
                            "request_id": req_id,
                        },
                        headers={"X-Request-ID": req_id},
                    )
            except ValueError:
                pass

        t0 = time.perf_counter()
        response = await call_next(request)
        duration_s = time.perf_counter() - t0
        route_obj = request.scope.get("route")
        route_path = getattr(route_obj, "path", request.url.path)

        METRICS.record_http(request.method, str(route_path), response.status_code, duration_s)
        response.headers["X-Request-ID"] = req_id
        _logger.info(
            "http_request",
            extra={
                "route": str(route_path),
                "method": request.method,
                "status_code": response.status_code,
                "duration_ms": round(duration_s * 1000.0, 3),
            },
        )
        return response
