"""Generic UPI & Bank settlement CSV/TSV/JSON parsers (backward compatible with v2.x)."""

from __future__ import annotations

from ..models import BankSettlement, UpiTransaction
from .base import (
    BaseStatementParser,
    extract_merchant_from_narration,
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


class GenericUpiParser(BaseStatementParser[UpiTransaction]):
    institution = "generic_upi"
    kind = "upi"
    expected_columns = ("tx_id", "ref_id", "date", "merchant", "category", "type", "status", "amount")
    signature_headers = ("tx_id", "ref_id", "merchant", "category", "amount")

    def parse_row(self, row: dict[str, str], row_number: int) -> UpiTransaction:
        tx_id = pick(row, ("tx_id", "transaction_id", "id")) or f"UPI-{row_number:06d}"
        merchant = normalize_text(pick(row, ("merchant", "merchant_name", "description"), "Unknown"))
        ref_id = pick(row, ("ref_id", "utr", "rrn", "reference_id")) or extract_ref_id(merchant)
        tx_date = parse_ist_datetime(pick(row, ("date", "tx_date", "timestamp", "txn_date")))
        amount = parse_inr_amount(pick(row, ("amount", "amt", "amount_inr")))
        tx_type = normalize_tx_type(pick(row, ("type", "tx_type", "transaction_type"), "DEBIT"), narration=merchant)
        status = normalize_status(pick(row, ("status",), "COMPLETED"), default="COMPLETED")
        category = infer_category(merchant, pick(row, ("category",)))
        vpa = pick(row, ("vpa", "upi_id")) or extract_vpa(merchant)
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
            institution=pick(row, ("institution",), self.institution),
            row_number=row_number,
        )


class GenericBankParser(BaseStatementParser[BankSettlement]):
    institution = "generic_bank"
    kind = "bank"
    expected_columns = ("bank_id", "ref_id", "date", "status", "amount")
    signature_headers = ("bank_id", "ref_id", "date", "status", "amount")

    def parse_row(self, row: dict[str, str], row_number: int) -> BankSettlement:
        narration = pick(row, ("narration", "description", "remarks", "particulars"))
        ref_id = pick(row, ("ref_id", "utr", "rrn", "chq_ref_no")) or extract_ref_id(narration)
        tx_date = parse_ist_datetime(pick(row, ("date", "value_dt", "txn_date", "timestamp")))
        amount = abs(parse_inr_amount(pick(row, ("amount", "amt", "amount_inr"))))
        status = normalize_status(pick(row, ("status",), "SETTLED"), default="SETTLED")
        bank_id = pick(row, ("bank_id", "tx_id", "id")) or f"BNK-{row_number:06d}"
        merchant_hint = pick(row, ("merchant", "merchant_hint")) or (
            extract_merchant_from_narration(narration) if narration else ""
        )
        return BankSettlement(
            bank_id=bank_id,
            ref_id=ref_id.upper(),
            tx_date=tx_date,
            status=status,
            amount=amount,
            institution=pick(row, ("institution",), self.institution),
            narration=narration,
            merchant_hint=merchant_hint,
            row_number=row_number,
        )
