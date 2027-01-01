"""Typed sync and async httpx SDK clients for the json-schema-self-healer FastAPI service."""

from __future__ import annotations

from types import TracebackType
from typing import Any

import httpx

from ..exceptions import SdkApiError
from ..schemas import (
    BatchHealRequest,
    BatchHealResponse,
    CodingEvalBatchRequest,
    CodingEvalBatchResponse,
    HealingPolicy,
    HealRequest,
    HealResponse,
    HealthResponse,
    ValidateRequest,
    ValidateResponse,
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


class HealerClient:
    """Synchronous typed client backed by httpx.Client."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8002",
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

    def __enter__(self) -> HealerClient:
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

    def heal(
        self,
        raw: str,
        schema: dict[str, Any] | None = None,
        *,
        policy: HealingPolicy = HealingPolicy.STRICT,
        include_diff: bool = True,
        include_patch: bool = True,
    ) -> HealResponse:
        payload = HealRequest(
            raw=raw,
            schema=schema,
            policy=policy,
            include_diff=include_diff,
            include_patch=include_patch,
        ).model_dump(by_alias=True)
        resp = self._client.post("/v1/heal", json=payload)
        _raise_for_status(resp)
        return HealResponse.model_validate(resp.json())

    def heal_batch(
        self,
        payloads: list[str],
        schema: dict[str, Any] | None = None,
        *,
        policy: HealingPolicy = HealingPolicy.STRICT,
    ) -> BatchHealResponse:
        payload = BatchHealRequest(
            payloads=payloads,
            schema=schema,
            policy=policy,
        ).model_dump(by_alias=True)
        resp = self._client.post("/v1/heal/batch", json=payload)
        _raise_for_status(resp)
        return BatchHealResponse.model_validate(resp.json())

    def validate(self, data: Any, schema: dict[str, Any]) -> ValidateResponse:
        payload = ValidateRequest(data=data, schema=schema).model_dump(by_alias=True)
        resp = self._client.post("/v1/validate", json=payload)
        _raise_for_status(resp)
        return ValidateResponse.model_validate(resp.json())

    def eval_coding(self, request: CodingEvalBatchRequest) -> CodingEvalBatchResponse:
        resp = self._client.post("/v1/eval/coding", json=request.model_dump())
        _raise_for_status(resp)
        return CodingEvalBatchResponse.model_validate(resp.json())

    def list_presets(self) -> dict[str, dict[str, Any]]:
        resp = self._client.get("/v1/presets")
        _raise_for_status(resp)
        data = resp.json()
        if not isinstance(data, dict):
            raise SdkApiError("Unexpected presets response shape.")
        return data


class AsyncHealerClient:
    """Asynchronous typed client backed by httpx.AsyncClient."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8002",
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

    async def __aenter__(self) -> AsyncHealerClient:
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

    async def heal(
        self,
        raw: str,
        schema: dict[str, Any] | None = None,
        *,
        policy: HealingPolicy = HealingPolicy.STRICT,
        include_diff: bool = True,
        include_patch: bool = True,
    ) -> HealResponse:
        payload = HealRequest(
            raw=raw,
            schema=schema,
            policy=policy,
            include_diff=include_diff,
            include_patch=include_patch,
        ).model_dump(by_alias=True)
        resp = await self._client.post("/v1/heal", json=payload)
        _raise_for_status(resp)
        return HealResponse.model_validate(resp.json())

    async def heal_batch(
        self,
        payloads: list[str],
        schema: dict[str, Any] | None = None,
        *,
        policy: HealingPolicy = HealingPolicy.STRICT,
    ) -> BatchHealResponse:
        payload = BatchHealRequest(
            payloads=payloads,
            schema=schema,
            policy=policy,
        ).model_dump(by_alias=True)
        resp = await self._client.post("/v1/heal/batch", json=payload)
        _raise_for_status(resp)
        return BatchHealResponse.model_validate(resp.json())

    async def validate(self, data: Any, schema: dict[str, Any]) -> ValidateResponse:
        payload = ValidateRequest(data=data, schema=schema).model_dump(by_alias=True)
        resp = await self._client.post("/v1/validate", json=payload)
        _raise_for_status(resp)
        return ValidateResponse.model_validate(resp.json())

    async def eval_coding(self, request: CodingEvalBatchRequest) -> CodingEvalBatchResponse:
        resp = await self._client.post("/v1/eval/coding", json=request.model_dump())
        _raise_for_status(resp)
        return CodingEvalBatchResponse.model_validate(resp.json())

    async def list_presets(self) -> dict[str, dict[str, Any]]:
        resp = await self._client.get("/v1/presets")
        _raise_for_status(resp)
        data = resp.json()
        if not isinstance(data, dict):
            raise SdkApiError("Unexpected presets response shape.")
        return data
