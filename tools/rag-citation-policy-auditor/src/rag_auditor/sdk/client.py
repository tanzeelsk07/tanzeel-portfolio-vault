"""Typed sync and async httpx clients for the rag-citation-policy-auditor FastAPI service."""

from __future__ import annotations

from types import TracebackType
from typing import Any

import httpx

from ..exceptions import SdkApiError
from ..schemas import (
    AuditHistoryItem,
    AuditRequest,
    AuditResponse,
    BatchAuditRequest,
    BatchAuditResponse,
    ComplianceTrendPoint,
    HealthResponse,
)


def _raise_for_status(response: httpx.Response) -> None:
    if response.status_code >= 400:
        detail = response.text
        try:
            body = response.json()
            if isinstance(body, dict) and "detail" in body:
                detail = str(body["detail"])
        except ValueError:
            pass
        raise SdkApiError(
            f"HTTP {response.status_code} from {response.request.method} {response.request.url.path}: {detail}",
            http_status=response.status_code,
        )


class AuditorClient:
    """Synchronous typed client backed by httpx.Client."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8003",
        *,
        timeout: float = 15.0,
        headers: dict[str, str] | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout,
            headers=headers,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> AuditorClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def health(self) -> HealthResponse:
        resp = self._client.get("/health")
        _raise_for_status(resp)
        return HealthResponse.model_validate(resp.json())

    def metrics(self) -> str:
        resp = self._client.get("/metrics")
        _raise_for_status(resp)
        return resp.text

    def audit(self, request: AuditRequest) -> AuditResponse:
        resp = self._client.post("/v1/audit", json=request.model_dump())
        _raise_for_status(resp)
        return AuditResponse.model_validate(resp.json())

    def audit_batch(self, request: BatchAuditRequest) -> BatchAuditResponse:
        resp = self._client.post("/v1/audit/batch", json=request.model_dump())
        _raise_for_status(resp)
        return BatchAuditResponse.model_validate(resp.json())

    def list_policies(self) -> list[dict[str, Any]]:
        resp = self._client.get("/v1/policies")
        _raise_for_status(resp)
        data = resp.json()
        if not isinstance(data, list):
            raise SdkApiError("Unexpected policies response shape.")
        return data

    def history(self, *, limit: int = 50, language: str | None = None) -> list[AuditHistoryItem]:
        params: dict[str, Any] = {"limit": limit}
        if language:
            params["language"] = language
        resp = self._client.get("/v1/history", params=params)
        _raise_for_status(resp)
        return [AuditHistoryItem.model_validate(item) for item in resp.json()]

    def trends(self, *, days: int = 30) -> list[ComplianceTrendPoint]:
        resp = self._client.get("/v1/trends", params={"days": days})
        _raise_for_status(resp)
        return [ComplianceTrendPoint.model_validate(item) for item in resp.json()]


class AsyncAuditorClient:
    """Asynchronous typed client backed by httpx.AsyncClient."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8003",
        *,
        timeout: float = 15.0,
        headers: dict[str, str] | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=timeout,
            headers=headers,
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncAuditorClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def health(self) -> HealthResponse:
        resp = await self._client.get("/health")
        _raise_for_status(resp)
        return HealthResponse.model_validate(resp.json())

    async def audit(self, request: AuditRequest) -> AuditResponse:
        resp = await self._client.post("/v1/audit", json=request.model_dump())
        _raise_for_status(resp)
        return AuditResponse.model_validate(resp.json())

    async def audit_batch(self, request: BatchAuditRequest) -> BatchAuditResponse:
        resp = await self._client.post("/v1/audit/batch", json=request.model_dump())
        _raise_for_status(resp)
        return BatchAuditResponse.model_validate(resp.json())

    async def list_policies(self) -> list[dict[str, Any]]:
        resp = await self._client.get("/v1/policies")
        _raise_for_status(resp)
        data = resp.json()
        if not isinstance(data, list):
            raise SdkApiError("Unexpected policies response shape.")
        return data

    async def history(self, *, limit: int = 50, language: str | None = None) -> list[AuditHistoryItem]:
        params: dict[str, Any] = {"limit": limit}
        if language:
            params["language"] = language
        resp = await self._client.get("/v1/history", params=params)
        _raise_for_status(resp)
        return [AuditHistoryItem.model_validate(item) for item in resp.json()]

    async def trends(self, *, days: int = 30) -> list[ComplianceTrendPoint]:
        resp = await self._client.get("/v1/trends", params={"days": days})
        _raise_for_status(resp)
        return [ComplianceTrendPoint.model_validate(item) for item in resp.json()]
