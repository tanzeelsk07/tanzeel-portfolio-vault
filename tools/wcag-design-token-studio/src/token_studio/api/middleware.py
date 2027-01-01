"""HTTP middleware: request IDs, structured JSON access logs, payload cap, and security headers."""

from __future__ import annotations

import time
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse

from ..logging_config import get_logger, set_request_id
from ..metrics import METRICS

_MAX_BODY_BYTES = 8 * 1024 * 1024
_LOG = get_logger("api.access")


class ObservabilityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        set_request_id(req_id)

        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > _MAX_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "error_code": "PAYLOAD_TOO_LARGE",
                            "message": f"Request payload exceeds {_MAX_BODY_BYTES} bytes limit.",
                            "request_id": req_id,
                        },
                        headers={"X-Request-ID": req_id},
                    )
            except ValueError:
                pass

        started = time.perf_counter()
        response = await call_next(request)
        elapsed_s = time.perf_counter() - started
        route = request.url.path
        METRICS.record_http(request.method, route, response.status_code, elapsed_s)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"

        _LOG.info(
            "http_request",
            extra={
                "route": route,
                "method": request.method,
                "status_code": response.status_code,
                "duration_ms": round(elapsed_s * 1000.0, 2),
            },
        )
        return response
