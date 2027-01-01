"""Report export endpoints (CSV, JSON, Markdown, HTML)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse

from ..reporters import batch_dict_to_report, export_report
from ..storage.sqlite_ledger import SqliteLedger
from .dependencies import get_ledger

router = APIRouter(prefix="/v1/reports", tags=["Reports"])


@router.get("/{batch_id}/export", response_class=PlainTextResponse, summary="Export reconciliation batch as CSV, JSON, Markdown, or HTML")
def export_batch(
    batch_id: str,
    format: str = Query(default="json", pattern="^(json|csv|md|markdown|html)$"),
    ledger: SqliteLedger = Depends(get_ledger),
) -> PlainTextResponse:
    batch = ledger.get_batch(batch_id)
    report = batch_dict_to_report(batch)
    payload, media_type = export_report(report, format)
    return PlainTextResponse(content=payload, media_type=media_type)
