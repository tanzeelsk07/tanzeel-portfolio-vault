"""Paytm passbook / UPI export CSV/TSV/JSON parser."""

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


class PaytmParser(BaseStatementParser[UpiTransaction]):
    institution = "paytm"
    kind = "upi"
    expected_columns = (
        "date",
        "activity",
        "source_destination",
        "wallet_tx_id",
        "upi_ref_no",
        "debit",
        "credit",
        "status",
    )
    signature_headers = ("activity", "source_destination", "wallet_tx_id", "upi_ref_no")

    def parse_row(self, row: dict[str, str], row_number: int) -> UpiTransaction:
        tx_id = pick(row, ("wallet_tx_id", "tx_id", "order_id")) or f"PTM-{row_number:06d}"
        activity = normalize_text(pick(row, ("activity", "merchant", "description"), "Unknown Merchant"))
        src_dest = normalize_text(pick(row, ("source_destination", "vpa", "upi_id")))
        ref_id = pick(row, ("upi_ref_no", "ref_id", "utr", "rrn")) or extract_ref_id(f"{activity} {src_dest}")
        tx_date = parse_ist_datetime(pick(row, ("date", "txn_date", "timestamp")))
        raw_debit = pick(row, ("debit", "amount_debited"))
        raw_credit = pick(row, ("credit", "amount_credited"))
        raw_amt = pick(row, ("amount",))
        if raw_debit:
            amount = abs(parse_inr_amount(raw_debit))
            tx_type = normalize_tx_type(pick(row, ("type",), "DEBIT"), narration=activity)
        elif raw_credit:
            amount = abs(parse_inr_amount(raw_credit))
            tx_type = normalize_tx_type(pick(row, ("type",), "CREDIT"), narration=activity)
        else:
            amount = parse_inr_amount(raw_amt)
            tx_type = normalize_tx_type(pick(row, ("type",)), narration=activity)
        status = normalize_status(pick(row, ("status",)), default="COMPLETED")
        merchant = activity.removeprefix("Paid to ").removeprefix("Refund: ").strip() or activity
        vpa = extract_vpa(src_dest) or extract_vpa(activity)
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
