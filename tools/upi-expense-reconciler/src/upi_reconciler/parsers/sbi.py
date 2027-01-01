"""State Bank of India (SBI) account statement parser."""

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


class SbiBankParser(BaseStatementParser[BankSettlement]):
    institution = "sbi"
    kind = "bank"
    expected_columns = (
        "txn_date",
        "value_date",
        "description",
        "ref_no_cheque_no",
        "debit",
        "credit",
        "balance",
    )
    signature_headers = ("txn_date", "value_date", "ref_no_cheque_no", "debit", "credit")

    def parse_row(self, row: dict[str, str], row_number: int) -> BankSettlement:
        narration = pick(row, ("description", "narration", "remarks"))
        ref_id = pick(row, ("ref_no_cheque_no", "ref_no", "ref_id")) or extract_ref_id(narration)
        if not ref_id:
            ref_id = f"SBI-ROW-{row_number:06d}"
        amount, _ = resolve_bank_amount(
            row,
            amount_keys=("amount",),
            debit_keys=("debit", "debit_amt", "withdrawal"),
            credit_keys=("credit", "credit_amt", "deposit"),
        )
        tx_date = parse_ist_datetime(pick(row, ("txn_date", "value_date", "date")))
        status = normalize_status(pick(row, ("status",)) or "SETTLED", default="SETTLED")
        bank_id = pick(row, ("bank_id", "tx_id")) or f"SBI-{row_number:06d}"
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
