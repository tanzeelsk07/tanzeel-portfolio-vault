"""Domain exceptions with stable error codes and HTTP status mappings."""

from __future__ import annotations


class TokenStudioError(Exception):
    error_code: str = "TOKEN_STUDIO_ERROR"
    http_status: int = 500

    def __init__(self, message: str, *, error_code: str | None = None, http_status: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if http_status is not None:
            self.http_status = http_status


class InvalidColorError(TokenStudioError):
    error_code = "INVALID_COLOR"
    http_status = 400


class DtcgParseError(TokenStudioError):
    error_code = "DTCG_PARSE_ERROR"
    http_status = 400


class ExportFormatError(TokenStudioError):
    error_code = "UNSUPPORTED_EXPORT_FORMAT"
    http_status = 400


class PresetNotFoundError(TokenStudioError):
    error_code = "PRESET_NOT_FOUND"
    http_status = 404


class SdkApiError(TokenStudioError):
    error_code = "SDK_API_ERROR"
    http_status = 502
