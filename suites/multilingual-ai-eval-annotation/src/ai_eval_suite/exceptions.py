"""Domain exceptions with stable error codes and HTTP status mappings."""

from __future__ import annotations


class EvalSuiteError(Exception):
    error_code: str = "EVAL_SUITE_ERROR"
    http_status: int = 500

    def __init__(self, message: str, *, error_code: str | None = None, http_status: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if http_status is not None:
            self.http_status = http_status


class ValidationInputError(EvalSuiteError):
    error_code = "INVALID_INPUT"
    http_status = 400


class RubricNotFoundError(EvalSuiteError):
    error_code = "RUBRIC_NOT_FOUND"
    http_status = 404


class SandboxError(EvalSuiteError):
    error_code = "SANDBOX_ERROR"
    http_status = 400


class StorageError(EvalSuiteError):
    error_code = "STORAGE_ERROR"
    http_status = 500


class SdkApiError(EvalSuiteError):
    error_code = "SDK_API_ERROR"
    http_status = 502
