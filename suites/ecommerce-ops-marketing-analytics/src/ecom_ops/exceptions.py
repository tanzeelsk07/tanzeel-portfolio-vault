"""Domain exceptions with stable error codes and HTTP status mappings."""

from __future__ import annotations


class EcomOpsError(Exception):
    error_code: str = "ECOM_OPS_ERROR"
    http_status: int = 500

    def __init__(self, message: str, *, error_code: str | None = None, http_status: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if http_status is not None:
            self.http_status = http_status


class ValidationInputError(EcomOpsError):
    error_code = "INVALID_INPUT"
    http_status = 400


class PolicyNotFoundError(EcomOpsError):
    error_code = "POLICY_NOT_FOUND"
    http_status = 404


class WarehouseError(EcomOpsError):
    error_code = "WAREHOUSE_ERROR"
    http_status = 500


class SdkApiError(EcomOpsError):
    error_code = "SDK_API_ERROR"
    http_status = 502
