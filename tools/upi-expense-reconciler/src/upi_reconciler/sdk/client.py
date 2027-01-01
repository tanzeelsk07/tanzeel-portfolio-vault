"""Typed synchronous and asynchronous HTTP SDK clients for the Reconciliation API."""

from __future__ import annotations

from typing import Any

import httpx

from ..exceptions import SdkApiError
from ..schemas import (
    HealthResponse,
    ParserDetectResponse,
    ParserInfoSchema,
    QualityScorecardSchema,
    ReconciliationBatchRequest,
    ReconciliationReportSchema,
)


class ReconcilerClient:
    """Synchronous typed client wrapping all upi-expense-reconciler REST endpoints."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8001",
        *,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout, transport=transport)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> ReconcilerClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _raise_for_error(self, resp: httpx.Response) -> None:
        if resp.is_success:
            return
        raise SdkApiError(
            f"API error {resp.status_code} on {resp.request.url}: {resp.text[:240]}",
            http_status=resp.status_code,
        )

    def health(self) -> HealthResponse:
        resp = self._client.get("/health")
        self._raise_for_error(resp)
        return HealthResponse.model_validate(resp.json())

    def list_parsers(self) -> list[ParserInfoSchema]:
        resp = self._client.get("/v1/parsers")
        self._raise_for_error(resp)
        return [ParserInfoSchema.model_validate(item) for item in resp.json()]

    def detect_parser(self, headers: list[str]) -> ParserDetectResponse:
        resp = self._client.post("/v1/parsers/detect", json={"headers": headers})
        self._raise_for_error(resp)
        return ParserDetectResponse.model_validate(resp.json())

    def reconcile_batch(self, request: ReconciliationBatchRequest) -> ReconciliationReportSchema:
        resp = self._client.post("/v1/reconcile", json=request.model_dump(mode="json"))
        self._raise_for_error(resp)
        return ReconciliationReportSchema.model_validate(resp.json())

    def list_batches(self, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        resp = self._client.get("/v1/batches", params={"limit": limit, "offset": offset})
        self._raise_for_error(resp)
        data: list[dict[str, Any]] = resp.json()
        return data

    def get_batch(self, batch_id: str) -> dict[str, Any]:
        resp = self._client.get(f"/v1/batches/{batch_id}")
        self._raise_for_error(resp)
        data: dict[str, Any] = resp.json()
        return data

    def list_anomalies(
        self,
        *,
        batch_id: str | None = None,
        severity: str | None = None,
        code: str | None = None,
        min_risk: int = 0,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"min_risk": min_risk, "limit": limit}
        if batch_id:
            params["batch_id"] = batch_id
        if severity:
            params["severity"] = severity
        if code:
            params["code"] = code
        resp = self._client.get("/v1/anomalies", params=params)
        self._raise_for_error(resp)
        data: dict[str, Any] = resp.json()
        return data

    def profile_text(self, *, institution: str, content: str, file_format: str = "csv") -> QualityScorecardSchema:
        resp = self._client.post(
            "/v1/quality/profile",
            json={"institution": institution, "content": content, "file_format": file_format},
        )
        self._raise_for_error(resp)
        return QualityScorecardSchema.model_validate(resp.json())

    def export_report(self, batch_id: str, *, fmt: str = "json") -> str:
        resp = self._client.get(f"/v1/reports/{batch_id}/export", params={"format": fmt})
        self._raise_for_error(resp)
        return resp.text


class AsyncReconcilerClient:
    """Asynchronous typed client wrapping core upi-expense-reconciler REST endpoints."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8001",
        *,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout, transport=transport)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncReconcilerClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    def _raise_for_error(self, resp: httpx.Response) -> None:
        if resp.is_success:
            return
        raise SdkApiError(
            f"API error {resp.status_code} on {resp.request.url}: {resp.text[:240]}",
            http_status=resp.status_code,
        )

    async def health(self) -> HealthResponse:
        resp = await self._client.get("/health")
        self._raise_for_error(resp)
        return HealthResponse.model_validate(resp.json())

    async def reconcile_batch(self, request: ReconciliationBatchRequest) -> ReconciliationReportSchema:
        resp = await self._client.post("/v1/reconcile", json=request.model_dump(mode="json"))
        self._raise_for_error(resp)
        return ReconciliationReportSchema.model_validate(resp.json())

    async def analytics_cashflow(self) -> list[dict[str, Any]]:
        resp = await self._client.get("/v1/analytics/cashflow")
        self._raise_for_error(resp)
        data: list[dict[str, Any]] = resp.json()
        return data
