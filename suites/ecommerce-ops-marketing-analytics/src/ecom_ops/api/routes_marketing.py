"""Marketing analytics & DuckDB warehouse query endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..config import Settings
from ..marketing import (
    analyze_ab_test,
    audit_marketing_copy,
    compute_attribution,
    compute_unit_economics,
)
from ..metrics import METRICS
from ..schemas import (
    AbTestRequest,
    AbTestResponse,
    AttributionRequest,
    AttributionResponse,
    CopyAuditRequest,
    CopyAuditResponse,
    UnitEconomicsRequest,
    UnitEconomicsResponse,
)
from ..warehouse import OpsWarehouse
from .dependencies import get_app_settings, get_warehouse

router = APIRouter(prefix="/v1", tags=["marketing-and-warehouse"])


@router.post("/marketing/compliance", response_model=CopyAuditResponse)
def copy_compliance_endpoint(
    req: CopyAuditRequest,
    settings: Settings = Depends(get_app_settings),
) -> CopyAuditResponse:
    return audit_marketing_copy(req, settings.policies_dir)


@router.post("/marketing/attribution", response_model=AttributionResponse)
def attribution_endpoint(req: AttributionRequest) -> AttributionResponse:
    res = compute_attribution(req)
    METRICS.record_attribution(res.model.value)
    return res


@router.post("/marketing/ab-test", response_model=AbTestResponse)
def ab_test_endpoint(req: AbTestRequest) -> AbTestResponse:
    return analyze_ab_test(req)


@router.post("/marketing/unit-economics", response_model=UnitEconomicsResponse)
def unit_economics_endpoint(req: UnitEconomicsRequest) -> UnitEconomicsResponse:
    return compute_unit_economics(req)


@router.get("/warehouse/analytics/{model_name}")
def warehouse_analytics(model_name: str, wh: OpsWarehouse = Depends(get_warehouse)) -> dict[str, Any]:
    rows = wh.run_duckdb_analytics(model_name)
    return {"model": model_name, "row_count": len(rows), "rows": rows}
