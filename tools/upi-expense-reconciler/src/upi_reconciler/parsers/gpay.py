"""Google Pay (GPay) India UPI export CSV/TSV/JSON parser."""

from __future__ import annotations

from ..models import UpiTransaction
from .base import (
    BaseStatementParser,
    extract_ref_id,
    extract_vpa,
    infer_category,
    normalize_status,
    normalize_text,
    normalize_tx_type,
    parse_inr_amount,
    parse_ist_datetime,
    pick,
)


class GPayParser(BaseStatementParser[UpiTransaction]):
    institution = "gpay"
    kind = "upi"
    expected_columns = (
        "google_transaction_id",
        "upi_transaction_id",
        "transaction_time",
        "description",
        "vpa",
        "type",
        "status",
        "amount_inr",
    )
    signature_headers = ("google_transaction_id", "upi_transaction_id", "transaction_time", "amount_inr")

    def parse_row(self, row: dict[str, str], row_number: int) -> UpiTransaction:
        tx_id = pick(row, ("google_transaction_id", "tx_id", "transaction_id")) or f"GP-{row_number:06d}"
        desc = normalize_text(pick(row, ("description", "merchant", "merchant_name"), "Unknown Merchant"))
        merchant = desc.removeprefix("Paid to ").removeprefix("Refund from ").strip() or desc
        ref_id = pick(row, ("upi_transaction_id", "utr", "ref_id", "rrn")) or extract_ref_id(desc)
        tx_date = parse_ist_datetime(pick(row, ("transaction_time", "date", "timestamp")))
        amount = parse_inr_amount(pick(row, ("amount_inr", "amount")))
        tx_type = normalize_tx_type(pick(row, ("type",)), narration=desc)
        status = normalize_status(pick(row, ("status",)), default="COMPLETED")
        vpa = pick(row, ("vpa", "upi_id")) or extract_vpa(desc)
        category = infer_category(merchant, pick(row, ("category",)))
        return UpiTransaction(
            tx_id=tx_id,
            ref_id=ref_id.upper(),
            tx_date=tx_date,
            merchant=merchant,
            category=category,
            tx_type=tx_type,
            status=status,
            amount=amount,
            vpa=vpa.lower(),
            institution=self.institution,
            row_number=row_number,
        )
