"""Typed sync and async httpx clients for the Suite 1 FastAPI service (port 8005)."""

from __future__ import annotations

from typing import Any

import httpx

from ..exceptions import SdkApiError
from ..schemas import (
    AdjudicationRequest,
    AdjudicationResponse,
    CodeGradeRequest,
    CodeGradeResponse,
    HealthResponse,
    IaaRequest,
    IaaResponse,
    LeaderboardResponse,
    MultilingualAuditRequest,
    MultilingualAuditResponse,
    PairwiseVoteInput,
    RubricScoreRequest,
    RubricScoreResponse,
)


def _err_msg(resp: httpx.Response) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict):
            return str(body.get("message") or body.get("detail") or body)
    except ValueError:
        pass
    return resp.text or f"HTTP {resp.status_code}"


class AiEvalClient:
    """Synchronous typed client for multilingual-ai-eval-annotation."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8005",
        *,
        timeout: float = 15.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._owns = client is None
        self._client = client or httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout)

    def close(self) -> None:
        if self._owns:
            self._client.close()

    def __enter__(self) -> AiEvalClient:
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

    def submit_rating(self, req: RubricScoreRequest) -> RubricScoreResponse:
        return RubricScoreResponse.model_validate(
            self._req("POST", "/v1/annotations/rating", json_body=req.model_dump())
        )

    def submit_pairwise(self, vote: PairwiseVoteInput) -> LeaderboardResponse:
        return LeaderboardResponse.model_validate(
            self._req("POST", "/v1/annotations/pairwise", json_body=vote.model_dump())
        )

    def leaderboard(self) -> LeaderboardResponse:
        return LeaderboardResponse.model_validate(self._req("GET", "/v1/leaderboard"))

    def compute_iaa(self, req: IaaRequest) -> IaaResponse:
        return IaaResponse.model_validate(self._req("POST", "/v1/iaa", json_body=req.model_dump()))

    def adjudicate(self, req: AdjudicationRequest) -> AdjudicationResponse:
        return AdjudicationResponse.model_validate(self._req("POST", "/v1/adjudicate", json_body=req.model_dump()))

    def grade_code(self, req: CodeGradeRequest) -> CodeGradeResponse:
        return CodeGradeResponse.model_validate(self._req("POST", "/v1/coding/grade", json_body=req.model_dump()))

    def audit_multilingual(self, req: MultilingualAuditRequest) -> MultilingualAuditResponse:
        return MultilingualAuditResponse.model_validate(
            self._req("POST", "/v1/multilingual/audit", json_body=req.model_dump())
        )


class AsyncAiEvalClient:
    """Asynchronous typed client for multilingual-ai-eval-annotation."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8005",
        *,
        timeout: float = 15.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._owns = client is None
        self._client = client or httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=timeout)

    async def aclose(self) -> None:
        if self._owns:
            await self._client.aclose()

    async def __aenter__(self) -> AsyncAiEvalClient:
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

    async def compute_iaa(self, req: IaaRequest) -> IaaResponse:
        return IaaResponse.model_validate(await self._req("POST", "/v1/iaa", json_body=req.model_dump()))

    async def grade_code(self, req: CodeGradeRequest) -> CodeGradeResponse:
        return CodeGradeResponse.model_validate(await self._req("POST", "/v1/coding/grade", json_body=req.model_dump()))

    async def audit_multilingual(self, req: MultilingualAuditRequest) -> MultilingualAuditResponse:
        return MultilingualAuditResponse.model_validate(
            await self._req("POST", "/v1/multilingual/audit", json_body=req.model_dump())
        )
