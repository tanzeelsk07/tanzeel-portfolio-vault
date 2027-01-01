"""Compatibility bridge for legacy root ``reconciler.py`` callers (zero duplicated logic)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from .engine.matcher import ReconciliationEngine
from .models import BankSettlement, UpiTransaction
from .parsers.base import (
    infer_category,
    normalize_status,
    normalize_tx_type,
    parse_inr_amount,
    parse_ist_datetime,
)
from .reporters import batch_dict_to_report, to_csv, to_markdown
from .schemas import ReconciliationConfigSchema
from .storage.sqlite_ledger import save_to_sqlite


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return [
            {k.strip(): (v.strip() if v is not None else "") for k, v in row.items() if k is not None}
            for row in csv.DictReader(fh)
        ]


def _rows_to_upi(rows: list[dict[str, str]]) -> list[UpiTransaction]:
    out: list[UpiTransaction] = []
    for idx, r in enumerate(rows, start=1):
        merchant = r.get("merchant", "Unknown")
        out.append(
            UpiTransaction(
                tx_id=r.get("tx_id", f"UPI-{idx:06d}"),
                ref_id=r.get("ref_id", "").upper(),
                tx_date=parse_ist_datetime(r.get("date", "1970-01-01")),
                merchant=merchant,
                category=infer_category(merchant, r.get("category", "")),
                tx_type=normalize_tx_type(r.get("type", "DEBIT"), narration=merchant),
                status=normalize_status(r.get("status", "COMPLETED"), default="COMPLETED"),
                amount=parse_inr_amount(r.get("amount", "0")),
                row_number=idx,
            )
        )
    return out


def _rows_to_bank(rows: list[dict[str, str]]) -> list[BankSettlement]:
    out: list[BankSettlement] = []
    for idx, r in enumerate(rows, start=1):
        out.append(
            BankSettlement(
                bank_id=r.get("bank_id", f"BNK-{idx:06d}"),
                ref_id=r.get("ref_id", "").upper(),
                tx_date=parse_ist_datetime(r.get("date", "1970-01-01")),
                status=normalize_status(r.get("status", "SETTLED"), default="SETTLED"),
                amount=abs(parse_inr_amount(r.get("amount", "0"))),
                row_number=idx,
            )
        )
    return out


def reconcile_records(
    upi_rows: list[dict[str, str]],
    bank_rows: list[dict[str, str]],
    duplicate_window_minutes: int = 30,
    rounding_tolerance: float = 0.05,
    high_value_threshold: float = 10_000.0,
) -> dict[str, Any]:
    cfg = ReconciliationConfigSchema(
        duplicate_window_minutes=duplicate_window_minutes,
        rounding_tolerance_inr=rounding_tolerance,
        high_value_threshold_inr=high_value_threshold,
        enable_split_matching=False,
        enable_fuzzy_matching=False,
    )
    report = ReconciliationEngine(cfg).run(_rows_to_upi(upi_rows), _rows_to_bank(bank_rows))
    return report.to_dict()


def persist_sqlite(
    db_path: Path,
    upi_rows: list[dict[str, str]],
    bank_rows: list[dict[str, str]],
    report: dict[str, Any],
) -> None:
    save_to_sqlite(db_path, _rows_to_upi(upi_rows), _rows_to_bank(bank_rows), batch_dict_to_report(report))


def format_markdown(report: dict[str, Any]) -> str:
    return to_markdown(batch_dict_to_report(report))


def format_csv(report: dict[str, Any]) -> str:
    return to_csv(batch_dict_to_report(report))
