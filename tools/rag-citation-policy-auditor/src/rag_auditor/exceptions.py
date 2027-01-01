"""Domain exceptions with stable error codes and HTTP status mappings."""

from __future__ import annotations


class AuditorError(Exception):
    error_code: str = "AUDITOR_ERROR"
    http_status: int = 500

    def __init__(self, message: str, *, error_code: str | None = None, http_status: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if http_status is not None:
            self.http_status = http_status


class PolicyNotFoundError(AuditorError):
    error_code = "POLICY_PACK_NOT_FOUND"
    http_status = 404


class PolicyValidationError(AuditorError):
    error_code = "POLICY_VALIDATION_ERROR"
    http_status = 400


class AuditNotFoundError(AuditorError):
    error_code = "AUDIT_RUN_NOT_FOUND"
    http_status = 404


class StorageError(AuditorError):
    error_code = "STORAGE_ERROR"
    http_status = 500


class SdkApiError(AuditorError):
    error_code = "SDK_API_ERROR"
    http_status = 502
