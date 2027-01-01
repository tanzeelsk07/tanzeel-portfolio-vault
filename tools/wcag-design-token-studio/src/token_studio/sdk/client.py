"""Typed sync and async httpx clients for wcag-design-token-studio REST API."""

from __future__ import annotations

from typing import Any

import httpx

from ..exceptions import SdkApiError
from ..schemas import (
    CvdAuditRequest,
    CvdAuditResponse,
    ExportFormat,
    ExportRequest,
    ExportResponse,
    HealthResponse,
    PaletteAuditRequest,
    PaletteAuditResponse,
    RemediationRequest,
    RemediationResult,
    UxAuditRequest,
    UxAuditResponse,
)


def _extract_error(response: httpx.Response) -> str:
    try:
        body = response.json()
        if isinstance(body, dict):
            return str(body.get("message") or body.get("detail") or body)
    except ValueError:
        pass
    return response.text or f"HTTP {response.status_code}"


class TokenStudioClient:
    """Synchronous typed client for the Token Studio FastAPI service."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8004",
        *,
        timeout: float = 15.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> TokenStudioClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _request_json(self, method: str, path: str, *, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = self._client.request(method, path, json=json_body)
        if resp.status_code >= 400:
            raise SdkApiError(f"{method} {path} failed ({resp.status_code}): {_extract_error(resp)}", http_status=resp.status_code)
        data = resp.json()
        if not isinstance(data, dict):
            raise SdkApiError(f"Expected JSON object from {path}")
        return data

    def health(self) -> HealthResponse:
        return HealthResponse.model_validate(self._request_json("GET", "/health"))

    def audit_palette(self, tokens: dict[str, str], *, min_ratio: float = 4.5) -> PaletteAuditResponse:
        payload = PaletteAuditRequest(tokens=tokens, min_ratio=min_ratio).model_dump()
        return PaletteAuditResponse.model_validate(self._request_json("POST", "/v1/audit", json_body=payload))

    def remediate(
        self,
        fg_hex: str,
        bg_hex: str,
        *,
        target_wcag: float = 4.5,
        target_apca: float | None = None,
        lock_chroma: bool = False,
    ) -> RemediationResult:
        payload = RemediationRequest(
            fg_hex=fg_hex,
            bg_hex=bg_hex,
            target_wcag=target_wcag,
            target_apca=target_apca,
            lock_chroma=lock_chroma,
        ).model_dump()
        return RemediationResult.model_validate(self._request_json("POST", "/v1/remediate", json_body=payload))

    def audit_cvd(self, tokens: dict[str, str], *, min_delta_e: float = 0.08) -> CvdAuditResponse:
        payload = CvdAuditRequest(tokens=tokens, min_delta_e=min_delta_e).model_dump()
        return CvdAuditResponse.model_validate(self._request_json("POST", "/v1/cvd/audit", json_body=payload))

    def export(
        self,
        tokens: dict[str, Any],
        fmt: ExportFormat = ExportFormat.CSS,
        *,
        dark_tokens: dict[str, Any] | None = None,
    ) -> ExportResponse:
        payload = ExportRequest(tokens=tokens, format=fmt, dark_tokens=dark_tokens).model_dump()
        return ExportResponse.model_validate(self._request_json("POST", "/v1/export", json_body=payload))

    def audit_ux(self, req: UxAuditRequest) -> UxAuditResponse:
        return UxAuditResponse.model_validate(
            self._request_json("POST", "/v1/ux/audit", json_body=req.model_dump())
        )

    def list_presets(self) -> list[dict[str, Any]]:
        data = self._request_json("GET", "/v1/presets")
        items = data.get("presets", [])
        return [item for item in items if isinstance(item, dict)]

    def get_preset(self, preset_id: str) -> dict[str, Any]:
        return self._request_json("GET", f"/v1/presets/{preset_id}")


class AsyncTokenStudioClient:
    """Asynchronous typed client for the Token Studio FastAPI service."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8004",
        *,
        timeout: float = 15.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=timeout)

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> AsyncTokenStudioClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def _request_json(self, method: str, path: str, *, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = await self._client.request(method, path, json=json_body)
        if resp.status_code >= 400:
            raise SdkApiError(f"{method} {path} failed ({resp.status_code}): {_extract_error(resp)}", http_status=resp.status_code)
        data = resp.json()
        if not isinstance(data, dict):
            raise SdkApiError(f"Expected JSON object from {path}")
        return data

    async def health(self) -> HealthResponse:
        return HealthResponse.model_validate(await self._request_json("GET", "/health"))

    async def audit_palette(self, tokens: dict[str, str], *, min_ratio: float = 4.5) -> PaletteAuditResponse:
        payload = PaletteAuditRequest(tokens=tokens, min_ratio=min_ratio).model_dump()
        return PaletteAuditResponse.model_validate(await self._request_json("POST", "/v1/audit", json_body=payload))

    async def remediate(
        self,
        fg_hex: str,
        bg_hex: str,
        *,
        target_wcag: float = 4.5,
        target_apca: float | None = None,
        lock_chroma: bool = False,
    ) -> RemediationResult:
        payload = RemediationRequest(
            fg_hex=fg_hex,
            bg_hex=bg_hex,
            target_wcag=target_wcag,
            target_apca=target_apca,
            lock_chroma=lock_chroma,
        ).model_dump()
        return RemediationResult.model_validate(await self._request_json("POST", "/v1/remediate", json_body=payload))

    async def audit_cvd(self, tokens: dict[str, str], *, min_delta_e: float = 0.08) -> CvdAuditResponse:
        payload = CvdAuditRequest(tokens=tokens, min_delta_e=min_delta_e).model_dump()
        return CvdAuditResponse.model_validate(await self._request_json("POST", "/v1/cvd/audit", json_body=payload))

    async def export(
        self,
        tokens: dict[str, Any],
        fmt: ExportFormat = ExportFormat.CSS,
        *,
        dark_tokens: dict[str, Any] | None = None,
    ) -> ExportResponse:
        payload = ExportRequest(tokens=tokens, format=fmt, dark_tokens=dark_tokens).model_dump()
        return ExportResponse.model_validate(await self._request_json("POST", "/v1/export", json_body=payload))

    async def audit_ux(self, req: UxAuditRequest) -> UxAuditResponse:
        return UxAuditResponse.model_validate(
            await self._request_json("POST", "/v1/ux/audit", json_body=req.model_dump())
        )
