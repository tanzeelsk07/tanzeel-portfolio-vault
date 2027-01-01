"""FastAPI middleware for request-ID tracing, JSON access logs, payload guards, and Prometheus metrics."""

from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from ..logging_config import get_logger, set_request_id
from ..metrics import METRICS

log = get_logger("api.access")


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Assigns X-Request-ID, logs structured JSON access events, and updates Prometheus metrics."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        req_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        set_request_id(req_id)
        start = time.perf_counter()
        response: Response
        try:
            response = await call_next(request)
        except Exception:
            duration = time.perf_counter() - start
            route_tmpl = request.url.path
            METRICS.record_http(request.method, route_tmpl, 500, duration)
            log.exception(
                "unhandled_exception",
                extra={"method": request.method, "route": route_tmpl, "status_code": 500, "duration_ms": round(duration * 1000, 2)},
            )
            response = JSONResponse(
                status_code=500,
                content={"error_code": "INTERNAL_ERROR", "message": "Internal server error", "request_id": req_id},
            )
        duration = time.perf_counter() - start
        route_obj = request.scope.get("route")
        route_path = getattr(route_obj, "path", request.url.path)
        METRICS.record_http(request.method, route_path, response.status_code, duration)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Response-Time-Ms"] = f"{duration * 1000:.2f}"
        if route_path not in {"/health", "/metrics"}:
            log.info(
                "http_request",
                extra={
                    "method": request.method,
                    "route": route_path,
                    "status_code": response.status_code,
                    "duration_ms": round(duration * 1000, 2),
                },
            )
        return response


class PayloadLimitMiddleware(BaseHTTPMiddleware):
    """Rejects oversized HTTP bodies before parsing to bound process memory."""

    def __init__(self, app: object, max_bytes: int) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        cl = request.headers.get("content-length")
        if cl is not None and cl.isdigit() and int(cl) > self.max_bytes:
            req_id = request.headers.get("x-request-id") or str(uuid.uuid4())
            return JSONResponse(
                status_code=413,
                content={
                    "error_code": "PAYLOAD_TOO_LARGE",
                    "message": f"Payload exceeds {self.max_bytes} byte limit.",
                    "request_id": req_id,
                },
            )
        return await call_next(request)
