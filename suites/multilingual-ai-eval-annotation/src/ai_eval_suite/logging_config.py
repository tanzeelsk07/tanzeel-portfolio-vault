"""Structured JSON logging with request correlation IDs."""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

_REQUEST_ID: ContextVar[str] = ContextVar("eval_suite_request_id", default="-")
_SERVICE_NAME: ContextVar[str] = ContextVar("eval_suite_service_name", default="multilingual-ai-eval-annotation")


def set_request_id(request_id: str) -> None:
    _REQUEST_ID.set(request_id)


def get_request_id() -> str:
    return _REQUEST_ID.get()


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": _SERVICE_NAME.get(),
            "logger": record.name,
            "request_id": _REQUEST_ID.get(),
            "event": record.getMessage(),
        }
        for key in ("route", "method", "status_code", "duration_ms", "task_id", "language"):
            val = getattr(record, key, None)
            if val is not None:
                payload[key] = val
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(
    *,
    level: str = "INFO",
    fmt: str = "json",
    service_name: str = "multilingual-ai-eval-annotation",
) -> None:
    _SERVICE_NAME.set(service_name)
    root = logging.getLogger("ai_eval_suite")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    if fmt == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"ai_eval_suite.{name}")
