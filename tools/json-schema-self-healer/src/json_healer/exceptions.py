"""Domain exceptions with stable error codes and HTTP status mappings."""

from __future__ import annotations


class HealerError(Exception):
    error_code: str = "HEALER_ERROR"
    http_status: int = 500

    def __init__(self, message: str, *, error_code: str | None = None, http_status: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if http_status is not None:
            self.http_status = http_status


class LexerError(HealerError):
    error_code = "LEXER_ERROR"
    http_status = 400


class NestingDepthExceededError(HealerError):
    error_code = "NESTING_DEPTH_EXCEEDED"
    http_status = 400


class SchemaResolutionError(HealerError):
    error_code = "SCHEMA_RESOLUTION_ERROR"
    http_status = 400


class PayloadTooLargeError(HealerError):
    error_code = "PAYLOAD_TOO_LARGE"
    http_status = 413


class PresetNotFoundError(HealerError):
    error_code = "PRESET_NOT_FOUND"
    http_status = 404


class SdkApiError(HealerError):
    error_code = "SDK_API_ERROR"
    http_status = 502
