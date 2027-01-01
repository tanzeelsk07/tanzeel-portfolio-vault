"""Domain-specific exception hierarchy with machine-readable error codes."""

from __future__ import annotations


class ReconcilerError(Exception):
    """Base error carrying a stable code and HTTP-friendly status."""

    error_code: str = "RECONCILER_ERROR"
    http_status: int = 500

    def __init__(self, message: str, *, error_code: str | None = None, http_status: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if http_status is not None:
            self.http_status = http_status


class ParseError(ReconcilerError):
    error_code = "PARSE_ERROR"
    http_status = 400


class UnsupportedInstitutionError(ParseError):
    error_code = "UNSUPPORTED_INSTITUTION"
    http_status = 400


class PayloadTooLargeError(ReconcilerError):
    error_code = "PAYLOAD_TOO_LARGE"
    http_status = 413


class MigrationError(ReconcilerError):
    error_code = "MIGRATION_ERROR"
    http_status = 500


class BatchNotFoundError(ReconcilerError):
    error_code = "BATCH_NOT_FOUND"
    http_status = 404


class AnomalyNotFoundError(ReconcilerError):
    error_code = "ANOMALY_NOT_FOUND"
    http_status = 404


class ExportFormatError(ReconcilerError):
    error_code = "UNSUPPORTED_EXPORT_FORMAT"
    http_status = 400


class WarehouseError(ReconcilerError):
    error_code = "WAREHOUSE_ERROR"
    http_status = 500


class SdkApiError(ReconcilerError):
    error_code = "SDK_API_ERROR"
    http_status = 502
