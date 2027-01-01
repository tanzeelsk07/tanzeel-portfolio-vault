"""Batch reconciliation, file upload, and batch history endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from ..config import Settings
from ..engine.matcher import ReconciliationEngine
from ..exceptions import ParseError, PayloadTooLargeError
from ..metrics import METRICS
from ..models import BankSettlement, ReconciliationReport, UpiTransaction
from ..parsers import parse_bank_text, parse_upi_text
from ..quality import profile_parse_result
from ..schemas import (
    FindingSchema,
    MatchLinkSchema,
    QualityScorecardSchema,
    ReconciliationBatchRequest,
    ReconciliationReportSchema,
    ReconciliationSummarySchema,
    Severity,
)
from ..storage.sqlite_ledger import SqliteLedger
from .dependencies import get_app_settings, get_ledger

router = APIRouter(prefix="/v1", tags=["Reconciliation"])


def _to_report_schema(
    report: ReconciliationReport,
    *,
    quality_upi: QualityScorecardSchema | None = None,
    quality_bank: QualityScorecardSchema | None = None,
) -> ReconciliationReportSchema:
    s = report.summary
    return ReconciliationReportSchema(
        batch_id=report.batch_id,
        batch_label=report.batch_label,
        summary=ReconciliationSummarySchema(
            upi_rows=int(str(s["upi_rows"])),
            bank_rows=int(str(s["bank_rows"])),
            clean_matches=int(str(s["clean_matches"])),
            fuzzy_matches=int(str(s.get("fuzzy_matches", 0))),
            split_matches=int(str(s.get("split_matches", 0))),
            refund_pairs=int(str(s.get("refund_pairs", 0))),
            findings_count=int(str(s["findings_count"])),
            gross_spend=float(str(s["gross_spend"])),
            total_refunds=float(str(s["total_refunds"])),
            net_spend=float(str(s["net_spend"])),
            match_rate=float(str(s.get("match_rate", 0.0))),
            quarantined_upi_rows=int(str(s.get("quarantined_upi_rows", 0))),
            quarantined_bank_rows=int(str(s.get("quarantined_bank_rows", 0))),
            sla_breach_count=int(str(s.get("sla_breach_count", 0))),
            avg_settlement_lag_hours=float(str(s["avg_settlement_lag_hours"])) if s.get("avg_settlement_lag_hours") is not None else None,
            p95_settlement_lag_hours=float(str(s["p95_settlement_lag_hours"])) if s.get("p95_settlement_lag_hours") is not None else None,
            processing_ms=float(str(s.get("processing_ms", 0.0))),
            rows_per_sec=float(str(s.get("rows_per_sec", 0.0))),
        ),
        monthly_totals=report.monthly_totals,
        category_totals=report.category_totals,
        anomaly_counts=report.anomaly_counts,
        stage_counts=report.stage_counts,
        findings=[
            FindingSchema(
                finding_id=f.finding_id,
                code=f.code,
                severity=Severity(f.severity),
                stage=f.stage,
                tx_id=f.tx_id,
                ref_id=f.ref_id,
                detail=f.detail,
                risk_score=f.risk_score,
                reason_codes=list(f.reason_codes),
                recommended_action=f.recommended_action,
                amount_delta=f.amount_delta,
                matched_ids=list(f.matched_ids),
            )
            for f in report.findings
        ],
        match_links=[
            MatchLinkSchema(
                match_type=m.match_type,
                confidence=round(m.confidence, 4),
                upi_tx_ids=list(m.upi_tx_ids),
                bank_ids=list(m.bank_ids),
                ref_ids=list(m.ref_ids),
                amount_upi=round(m.amount_upi, 2),
                amount_bank=round(m.amount_bank, 2),
                settlement_lag_hours=round(m.settlement_lag_hours, 2) if m.settlement_lag_hours is not None else None,
                note=m.note,
            )
            for m in report.match_links
        ],
        quality_upi=quality_upi,
        quality_bank=quality_bank,
    )


@router.post("/reconcile", response_model=ReconciliationReportSchema, summary="Run live 6-stage reconciliation on normalized JSON records")
def reconcile_json(
    req: ReconciliationBatchRequest,
    ledger: SqliteLedger = Depends(get_ledger),
) -> ReconciliationReportSchema:
    upi_txs = [
        UpiTransaction(
            tx_id=r.tx_id,
            ref_id=r.ref_id.upper(),
            tx_date=r.tx_date.replace(tzinfo=None),
            merchant=r.merchant,
            category=r.category,
            tx_type=r.tx_type.upper(),
            status=r.status.upper(),
            amount=r.amount,
            vpa=r.vpa.lower(),
            institution=r.institution,
            currency=r.currency,
            row_number=r.row_number,
        )
        for r in req.upi_rows
    ]
    bank_txs = [
        BankSettlement(
            bank_id=b.bank_id,
            ref_id=b.ref_id.upper(),
            tx_date=b.tx_date.replace(tzinfo=None),
            status=b.status.upper(),
            amount=b.amount,
            institution=b.institution,
            narration=b.narration,
            merchant_hint=b.merchant_hint,
            currency=b.currency,
            row_number=b.row_number,
        )
        for b in req.bank_rows
    ]
    report = ReconciliationEngine(req.config).run(upi_txs, bank_txs, batch_label=req.batch_label)
    if req.persist:
        ledger.save_batch(upi_txs, bank_txs, report)
    METRICS.record_reconciliation(
        rows_processed=len(upi_txs) + len(bank_txs),
        rows_quarantined=0,
        anomaly_counts=report.anomaly_counts,
    )
    return _to_report_schema(report)


def _infer_fmt(filename: str | None) -> str:
    if not filename:
        return "csv"
    low = filename.lower()
    if low.endswith(".json"):
        return "json"
    if low.endswith(".tsv"):
        return "tsv"
    return "csv"


@router.post("/reconcile/upload", response_model=ReconciliationReportSchema, summary="Upload raw bank & UPI CSV/TSV/JSON statements for reconciliation")
async def reconcile_upload(
    upi_file: UploadFile = File(...),
    bank_file: UploadFile = File(...),
    upi_institution: str = Form(default="auto"),
    bank_institution: str = Form(default="auto"),
    batch_label: str = Form(default="uploaded-batch"),
    persist: bool = Form(default=True),
    settings: Settings = Depends(get_app_settings),
    ledger: SqliteLedger = Depends(get_ledger),
) -> ReconciliationReportSchema:
    upi_bytes = await upi_file.read()
    bank_bytes = await bank_file.read()
    if len(upi_bytes) + len(bank_bytes) > settings.max_upload_bytes:
        raise PayloadTooLargeError(f"Combined upload exceeds {settings.max_upload_bytes} bytes.")
    try:
        upi_text = upi_bytes.decode("utf-8-sig")
        bank_text = bank_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ParseError("Uploaded files must be UTF-8 encoded text.") from exc

    upi_res = parse_upi_text(upi_text, file_format=_infer_fmt(upi_file.filename), institution=upi_institution)
    bank_res = parse_bank_text(bank_text, file_format=_infer_fmt(bank_file.filename), institution=bank_institution)
    q_upi = profile_parse_result(upi_res)
    q_bank = profile_parse_result(bank_res)
    report = ReconciliationEngine().run(
        upi_res.records,
        bank_res.records,
        batch_label=batch_label,
        quarantined_upi=len(upi_res.quarantined),
        quarantined_bank=len(bank_res.quarantined),
    )
    if persist:
        ledger.save_batch(
            upi_res.records,
            bank_res.records,
            report,
            quarantined=[*upi_res.quarantined, *bank_res.quarantined],
        )
    METRICS.record_reconciliation(
        rows_processed=len(upi_res.records) + len(bank_res.records),
        rows_quarantined=len(upi_res.quarantined) + len(bank_res.quarantined),
        anomaly_counts=report.anomaly_counts,
    )
    return _to_report_schema(report, quality_upi=q_upi, quality_bank=q_bank)


@router.get("/batches", summary="List stored reconciliation batches")
def list_batches(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    ledger: SqliteLedger = Depends(get_ledger),
) -> list[dict[str, Any]]:
    return ledger.list_batches(limit=limit, offset=offset)


@router.get("/batches/{batch_id}", summary="Retrieve full reconciliation batch with findings and match links")
def get_batch(batch_id: str, ledger: SqliteLedger = Depends(get_ledger)) -> dict[str, Any]:
    return ledger.get_batch(batch_id)
