"""Axis Bank statement CSV/TSV/JSON parser."""

from __future__ import annotations

from ..models import BankSettlement
from .base import (
    BaseStatementParser,
    extract_merchant_from_narration,
    extract_ref_id,
    normalize_status,
    parse_ist_datetime,
    pick,
    resolve_bank_amount,
)


class AxisBankParser(BaseStatementParser[BankSettlement]):
    institution = "axis"
    kind = "bank"
    expected_columns = (
        "tran_date",
        "chqno",
        "particulars",
        "dr",
        "cr",
        "bal",
        "init_br",
    )
    signature_headers = ("tran_date", "chqno", "particulars", "dr", "cr")

    def parse_row(self, row: dict[str, str], row_number: int) -> BankSettlement:
        narration = pick(row, ("particulars", "description", "narration"))
        ref_id = pick(row, ("chqno", "ref_no", "ref_id", "rrn")) or extract_ref_id(narration)
        if not ref_id:
            ref_id = f"AXIS-ROW-{row_number:06d}"
        amount, _ = resolve_bank_amount(
            row,
            amount_keys=("amount",),
            debit_keys=("dr", "debit", "withdrawal"),
            credit_keys=("cr", "credit", "deposit"),
        )
        tx_date = parse_ist_datetime(pick(row, ("tran_date", "date", "value_date")))
        status = normalize_status(pick(row, ("status",)) or "SETTLED", default="SETTLED")
        bank_id = pick(row, ("bank_id", "tran_id")) or f"AXIS-{row_number:06d}"
        return BankSettlement(
            bank_id=bank_id,
            ref_id=ref_id.upper(),
            tx_date=tx_date,
            status=status,
            amount=amount,
            institution=self.institution,
            narration=narration,
            merchant_hint=extract_merchant_from_narration(narration),
            row_number=row_number,
        )
