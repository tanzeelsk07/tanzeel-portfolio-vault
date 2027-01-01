"""Typed sync and async httpx SDK clients for port 8006 FastAPI service."""

from __future__ import annotations

from typing import Any

import httpx

from ..exceptions import SdkApiError
from ..schemas import (
    AbTestRequest,
    AbTestResponse,
    AttributionRequest,
    AttributionResponse,
    CopyAuditRequest,
    CopyAuditResponse,
    HealthResponse,
    RefundCaseRequest,
    RefundCaseResponse,
    SlaPrediction,
    SlaTicketInput,
    TriageRequest,
    TriageResponse,
    UnitEconomicsRequest,
    UnitEconomicsResponse,
)


def _err_msg(resp: httpx.Response) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict):
            return str(body.get("message") or body.get("detail") or body)
    except ValueError:
        pass
    return resp.text or f"HTTP {resp.status_code}"


class EcomOpsClient:
    """Synchronous typed client for ecommerce-ops-marketing-analytics."""

    def __init__(self, base_url: str = "http://127.0.0.1:8006", *, timeout: float = 15.0, client: httpx.Client | None = None) -> None:
        self._owns = client is None
        self._client = client or httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout)

    def close(self) -> None:
        if self._owns:
            self._client.close()

    def __enter__(self) -> EcomOpsClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _req(self, method: str, path: str, *, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = self._client.request(method, path, json=json_body)
        if resp.status_code >= 400:
            raise SdkApiError(f"{method} {path} failed ({resp.status_code}): {_err_msg(resp)}", http_status=resp.status_code)
        data = resp.json()
        if not isinstance(data, dict):
            raise SdkApiError(f"Expected JSON object from {path}")
        return data

    def health(self) -> HealthResponse:
        return HealthResponse.model_validate(self._req("GET", "/health"))

    def triage(self, req: TriageRequest) -> TriageResponse:
        return TriageResponse.model_validate(self._req("POST", "/v1/support/triage", json_body=req.model_dump()))

    def predict_sla(self, req: SlaTicketInput) -> SlaPrediction:
        return SlaPrediction.model_validate(self._req("POST", "/v1/support/sla", json_body=req.model_dump()))

    def refund_check(self, req: RefundCaseRequest) -> RefundCaseResponse:
        return RefundCaseResponse.model_validate(self._req("POST", "/v1/support/refund-check", json_body=req.model_dump()))

    def audit_copy(self, req: CopyAuditRequest) -> CopyAuditResponse:
        return CopyAuditResponse.model_validate(self._req("POST", "/v1/marketing/compliance", json_body=req.model_dump()))

    def attribute(self, req: AttributionRequest) -> AttributionResponse:
        return AttributionResponse.model_validate(self._req("POST", "/v1/marketing/attribution", json_body=req.model_dump()))

    def ab_test(self, req: AbTestRequest) -> AbTestResponse:
        return AbTestResponse.model_validate(self._req("POST", "/v1/marketing/ab-test", json_body=req.model_dump()))

    def unit_economics(self, req: UnitEconomicsRequest) -> UnitEconomicsResponse:
        return UnitEconomicsResponse.model_validate(self._req("POST", "/v1/marketing/unit-economics", json_body=req.model_dump()))


class AsyncEcomOpsClient:
    """Asynchronous typed client for ecommerce-ops-marketing-analytics."""

    def __init__(self, base_url: str = "http://127.0.0.1:8006", *, timeout: float = 15.0, client: httpx.AsyncClient | None = None) -> None:
        self._owns = client is None
        self._client = client or httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=timeout)

    async def aclose(self) -> None:
        if self._owns:
            await self._client.aclose()

    async def __aenter__(self) -> AsyncEcomOpsClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def _req(self, method: str, path: str, *, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = await self._client.request(method, path, json=json_body)
        if resp.status_code >= 400:
            raise SdkApiError(f"{method} {path} failed ({resp.status_code}): {_err_msg(resp)}", http_status=resp.status_code)
        data = resp.json()
        if not isinstance(data, dict):
            raise SdkApiError(f"Expected JSON object from {path}")
        return data

    async def health(self) -> HealthResponse:
        return HealthResponse.model_validate(await self._req("GET", "/health"))

    async def ab_test(self, req: AbTestRequest) -> AbTestResponse:
        return AbTestResponse.model_validate(await self._req("POST", "/v1/marketing/ab-test", json_body=req.model_dump()))

    async def unit_economics(self, req: UnitEconomicsRequest) -> UnitEconomicsResponse:
        return UnitEconomicsResponse.model_validate(await self._req("POST", "/v1/marketing/unit-economics", json_body=req.model_dump()))
