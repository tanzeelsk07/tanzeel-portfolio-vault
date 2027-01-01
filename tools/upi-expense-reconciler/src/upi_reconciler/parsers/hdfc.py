"""HDFC Bank statement CSV/TSV/JSON parser."""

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


class HdfcBankParser(BaseStatementParser[BankSettlement]):
    institution = "hdfc"
    kind = "bank"
    expected_columns = (
        "date",
        "narration",
        "chq_ref_no",
        "value_dt",
        "withdrawal_amt",
        "deposit_amt",
        "closing_balance",
    )
    signature_headers = ("narration", "chq_ref_no", "value_dt", "withdrawal_amt", "deposit_amt")

    def parse_row(self, row: dict[str, str], row_number: int) -> BankSettlement:
        narration = pick(row, ("narration", "description", "particulars"))
        ref_id = pick(row, ("chq_ref_no", "ref_no", "ref_id", "utr")) or extract_ref_id(narration)
        if not ref_id:
            ref_id = f"HDFC-ROW-{row_number:06d}"
        amount, direction = resolve_bank_amount(
            row,
            amount_keys=("amount",),
            debit_keys=("withdrawal_amt", "debit_amt", "debit"),
            credit_keys=("deposit_amt", "credit_amt", "credit"),
        )
        tx_date = parse_ist_datetime(pick(row, ("value_dt", "date", "txn_date")))
        raw_status = pick(row, ("status",)) or ("SETTLED" if direction else "PENDING")
        status = normalize_status(raw_status, default="SETTLED")
        bank_id = pick(row, ("bank_id", "txn_id")) or f"HDFC-{row_number:06d}"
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
