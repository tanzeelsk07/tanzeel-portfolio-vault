"""ICICI Bank statement CSV/TSV/JSON parser."""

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


class IciciBankParser(BaseStatementParser[BankSettlement]):
    institution = "icici"
    kind = "bank"
    expected_columns = (
        "s_no",
        "value_date",
        "transaction_date",
        "cheque_number",
        "transaction_remarks",
        "withdrawal_amount_inr",
        "deposit_amount_inr",
        "balance_inr",
    )
    signature_headers = ("transaction_date", "transaction_remarks", "withdrawal_amount_inr", "deposit_amount_inr")

    def parse_row(self, row: dict[str, str], row_number: int) -> BankSettlement:
        narration = pick(row, ("transaction_remarks", "remarks", "narration"))
        ref_id = pick(row, ("cheque_number", "ref_id", "utr_no", "rrn")) or extract_ref_id(narration)
        if not ref_id:
            ref_id = f"ICICI-ROW-{row_number:06d}"
        amount, _ = resolve_bank_amount(
            row,
            amount_keys=("amount", "amount_inr"),
            debit_keys=("withdrawal_amount_inr", "withdrawal_amt", "debit"),
            credit_keys=("deposit_amount_inr", "deposit_amt", "credit"),
        )
        tx_date = parse_ist_datetime(pick(row, ("transaction_date", "value_date", "date")))
        status = normalize_status(pick(row, ("status",)) or "SETTLED", default="SETTLED")
        bank_id = pick(row, ("bank_id", "s_no")) or f"ICICI-{row_number:06d}"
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
