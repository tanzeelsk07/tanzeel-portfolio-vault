"""Typed sync and async httpx client wrappers for the UE5 QA FastAPI service."""

from __future__ import annotations

import httpx

from ue5_qa.schemas import (
    HealthResponse,
    RegressionReport,
    RegressionRequest,
    RubricGradeReport,
    RubricGradeRequest,
    RubricLanguage,
    RubricRule,
    TelemetryAnalyzeRequest,
    TelemetryReport,
    UefnAuditReport,
    UefnAuditRequest,
)


class Ue5QaClient:
    """Synchronous HTTP client for ue5-gamedev-qa-framework."""

    def __init__(self, base_url: str = "http://127.0.0.1:8007", timeout: float = 15.0) -> None:
        self._client = httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout)

    def close(self) -> None:
        self._client.close()

    def health(self) -> HealthResponse:
        resp = self._client.get("/health")
        resp.raise_for_status()
        return HealthResponse.model_validate(resp.json())

    def analyze_telemetry(self, req: TelemetryAnalyzeRequest) -> TelemetryReport:
        resp = self._client.post("/v1/telemetry/analyze", json=req.model_dump())
        resp.raise_for_status()
        return TelemetryReport.model_validate(resp.json())

    def compare_regression(self, req: RegressionRequest) -> RegressionReport:
        resp = self._client.post("/v1/regression/compare", json=req.model_dump())
        resp.raise_for_status()
        return RegressionReport.model_validate(resp.json())

    def audit_uefn(self, req: UefnAuditRequest) -> UefnAuditReport:
        resp = self._client.post("/v1/uefn/audit", json=req.model_dump())
        resp.raise_for_status()
        return UefnAuditReport.model_validate(resp.json())

    def grade_rubric(self, req: RubricGradeRequest) -> RubricGradeReport:
        resp = self._client.post("/v1/rubric/grade", json=req.model_dump())
        resp.raise_for_status()
        return RubricGradeReport.model_validate(resp.json())

    def list_rules(self, language: RubricLanguage | None = None) -> list[RubricRule]:
        params = {"language": language} if language else None
        resp = self._client.get("/v1/rubric/rules", params=params)
        resp.raise_for_status()
        return [RubricRule.model_validate(item) for item in resp.json()]


class AsyncUe5QaClient:
    """Asynchronous HTTP client for ue5-gamedev-qa-framework."""

    def __init__(self, base_url: str = "http://127.0.0.1:8007", timeout: float = 15.0) -> None:
        self._client = httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=timeout)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def health(self) -> HealthResponse:
        resp = await self._client.get("/health")
        resp.raise_for_status()
        return HealthResponse.model_validate(resp.json())

    async def analyze_telemetry(self, req: TelemetryAnalyzeRequest) -> TelemetryReport:
        resp = await self._client.post("/v1/telemetry/analyze", json=req.model_dump())
        resp.raise_for_status()
        return TelemetryReport.model_validate(resp.json())

    async def compare_regression(self, req: RegressionRequest) -> RegressionReport:
        resp = await self._client.post("/v1/regression/compare", json=req.model_dump())
        resp.raise_for_status()
        return RegressionReport.model_validate(resp.json())

    async def audit_uefn(self, req: UefnAuditRequest) -> UefnAuditReport:
        resp = await self._client.post("/v1/uefn/audit", json=req.model_dump())
        resp.raise_for_status()
        return UefnAuditReport.model_validate(resp.json())

    async def grade_rubric(self, req: RubricGradeRequest) -> RubricGradeReport:
        resp = await self._client.post("/v1/rubric/grade", json=req.model_dump())
        resp.raise_for_status()
        return RubricGradeReport.model_validate(resp.json())
