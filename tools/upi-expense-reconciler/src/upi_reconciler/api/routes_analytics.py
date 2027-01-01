"""DuckDB OLAP analytics endpoints (cashflow, merchants, categories, SLA, cohorts)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from ..storage.duckdb_warehouse import DuckDBWarehouse
from .dependencies import get_warehouse

router = APIRouter(prefix="/v1/analytics", tags=["Analytics"])


@router.get("/cashflow", summary="Monthly gross, refund, and net INR cashflow")
def cashflow(wh: DuckDBWarehouse = Depends(get_warehouse)) -> list[dict[str, Any]]:
    return wh.cashflow_monthly()


@router.get("/merchants", summary="Top merchants ranked by settled debit INR volume")
def merchants(
    limit: int = Query(default=20, ge=1, le=200),
    wh: DuckDBWarehouse = Depends(get_warehouse),
) -> list[dict[str, Any]]:
    return wh.top_merchants(limit=limit)


@router.get("/categories", summary="Monthly category spend cohorts")
def categories(wh: DuckDBWarehouse = Depends(get_warehouse)) -> list[dict[str, Any]]:
    return wh.category_cohorts()


@router.get("/sla", summary="Bank settlement latency SLA percentiles (avg & p95)")
def sla(wh: DuckDBWarehouse = Depends(get_warehouse)) -> list[dict[str, Any]]:
    return wh.bank_sla_percentiles()


@router.get("/cohorts", summary="Anomaly cohorts grouped by code, severity, and stage")
def cohorts(wh: DuckDBWarehouse = Depends(get_warehouse)) -> list[dict[str, Any]]:
    return wh.anomaly_cohorts()
