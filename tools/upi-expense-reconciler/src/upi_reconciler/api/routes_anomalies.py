"""Anomaly drill-down and standalone data-quality profiling endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from ..parsers import ParseResult, get_parser, parse_bank_text, parse_upi_text
from ..quality import profile_parse_result
from ..schemas import QualityProfileRequest, QualityScorecardSchema
from ..storage.sqlite_ledger import SqliteLedger
from .dependencies import get_ledger

router = APIRouter(prefix="/v1", tags=["Anomalies & Quality"])


@router.get("/anomalies", summary="Filter and paginate reconciliation anomalies")
def list_anomalies(
    batch_id: str | None = Query(default=None),
    code: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    min_risk: int = Query(default=0, ge=0, le=100),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    ledger: SqliteLedger = Depends(get_ledger),
) -> dict[str, Any]:
    return ledger.list_anomalies(
        batch_id=batch_id,
        code=code,
        severity=severity,
        min_risk=min_risk,
        limit=limit,
        offset=offset,
    )


@router.get("/anomalies/{finding_id}", summary="Inspect single anomaly with paired UPI and bank rows")
def get_anomaly(finding_id: str, ledger: SqliteLedger = Depends(get_ledger)) -> dict[str, Any]:
    return ledger.get_anomaly(finding_id)


@router.post("/quality/profile", response_model=QualityScorecardSchema, summary="Profile raw CSV/TSV/JSON statement for drift, nulls, and outliers")
def profile_statement(req: QualityProfileRequest) -> QualityScorecardSchema:
    res: ParseResult[Any]
    if req.institution == "auto":
        res = parse_upi_text(req.content, file_format=req.file_format, institution="auto")
    else:
        parser = get_parser(req.institution)
        res = (
            parse_bank_text(req.content, file_format=req.file_format, institution=req.institution)
            if parser.kind == "bank"
            else parse_upi_text(req.content, file_format=req.file_format, institution=req.institution)
        )
    return profile_parse_result(res)
