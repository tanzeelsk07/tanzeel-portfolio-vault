"""PhonePe UPI export CSV/TSV/JSON parser."""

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


class PhonePeParser(BaseStatementParser[UpiTransaction]):
    institution = "phonepe"
    kind = "upi"
    expected_columns = (
        "transaction_id",
        "utr",
        "date",
        "time",
        "merchant_name",
        "upi_id",
        "transaction_type",
        "status",
        "amount",
    )
    signature_headers = ("transaction_id", "utr", "merchant_name", "upi_id", "transaction_type")

    def parse_row(self, row: dict[str, str], row_number: int) -> UpiTransaction:
        tx_id = pick(row, ("transaction_id", "tx_id", "order_id")) or f"PP-{row_number:06d}"
        merchant = normalize_text(pick(row, ("merchant_name", "merchant", "paid_to", "description"), "Unknown Merchant"))
        ref_id = pick(row, ("utr", "rrn", "ref_id", "bank_reference_id")) or extract_ref_id(merchant)
        date_str = pick(row, ("date", "transaction_date", "timestamp"))
        time_str = pick(row, ("time",))
        ts_raw = f"{date_str} {time_str}".strip() if time_str and time_str not in date_str else date_str
        tx_date = parse_ist_datetime(ts_raw)
        amount = parse_inr_amount(pick(row, ("amount", "txn_amount", "amount_inr")))
        tx_type = normalize_tx_type(pick(row, ("transaction_type", "type")), narration=merchant)
        status = normalize_status(pick(row, ("status", "txn_status")), default="COMPLETED")
        vpa = pick(row, ("upi_id", "vpa")) or extract_vpa(merchant)
        category = infer_category(merchant, pick(row, ("category", "tag")))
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
