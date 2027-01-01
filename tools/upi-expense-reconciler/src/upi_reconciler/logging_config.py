"""Structured JSON logging with correlation/request ID propagation."""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

_REQUEST_ID: ContextVar[str] = ContextVar("upi_request_id", default="-")
_SERVICE_NAME: ContextVar[str] = ContextVar("upi_service_name", default="upi-expense-reconciler")


def set_request_id(request_id: str) -> None:
    _REQUEST_ID.set(request_id)


def get_request_id() -> str:
    return _REQUEST_ID.get()


def set_service_name(service_name: str) -> None:
    _SERVICE_NAME.set(service_name)


class JsonLogFormatter(logging.Formatter):
    """Formats log records as single-line UTC JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": _SERVICE_NAME.get(),
            "logger": record.name,
            "request_id": _REQUEST_ID.get(),
            "event": record.getMessage(),
        }
        for key in ("route", "method", "status_code", "duration_ms", "batch_id", "rows", "findings_count"):
            val = getattr(record, key, None)
            if val is not None:
                payload[key] = val
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(*, level: str = "INFO", fmt: str = "json", service_name: str = "upi-expense-reconciler") -> None:
    set_service_name(service_name)
    root = logging.getLogger("upi_reconciler")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    if fmt == "json":
        handler.setFormatter(JsonLogFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"upi_reconciler.{name}")
