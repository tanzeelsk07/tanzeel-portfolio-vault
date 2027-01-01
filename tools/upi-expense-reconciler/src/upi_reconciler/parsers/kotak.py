"""Kotak Mahindra Bank statement CSV/TSV/JSON parser."""

from __future__ import annotations

from ..models import BankSettlement
from .base import (
    BaseStatementParser,
    extract_merchant_from_narration,
    extract_ref_id,
    normalize_status,
    parse_inr_amount,
    parse_ist_datetime,
    pick,
)


class KotakBankParser(BaseStatementParser[BankSettlement]):
    institution = "kotak"
    kind = "bank"
    expected_columns = (
        "sl_no",
        "transaction_date",
        "value_date",
        "description",
        "chq_ref_no",
        "amount",
        "dr_cr",
        "balance",
    )
    signature_headers = ("sl_no", "transaction_date", "chq_ref_no", "dr_cr")

    def parse_row(self, row: dict[str, str], row_number: int) -> BankSettlement:
        narration = pick(row, ("description", "narration", "remarks"))
        ref_id = pick(row, ("chq_ref_no", "ref_no", "ref_id", "rrn")) or extract_ref_id(narration)
        if not ref_id:
            ref_id = f"KOTAK-ROW-{row_number:06d}"
        raw_amount = pick(row, ("amount", "withdrawal", "deposit"))
        amount = abs(parse_inr_amount(raw_amount))
        tx_date = parse_ist_datetime(pick(row, ("transaction_date", "value_date", "date")))
        status = normalize_status(pick(row, ("status",)) or "SETTLED", default="SETTLED")
        bank_id = pick(row, ("bank_id", "sl_no")) or f"KOTAK-{row_number:06d}"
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
