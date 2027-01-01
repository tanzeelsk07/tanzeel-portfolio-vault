from __future__ import annotations
import csv
from datetime import datetime
from pathlib import Path
from typing import List
from .models import BankSettlement, UpiTransaction


def parse_amount(raw: str) -> float:
    cleaned = str(raw).replace(",", "").replace("₹", "").replace("INR", "").strip()
    return round(float(cleaned or "0"), 2)


def parse_date(raw: str) -> datetime:
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw.strip(), fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported date format: {raw!r}")


def load_upi_csv(path: Path) -> List[UpiTransaction]:
    rows: List[UpiTransaction] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append(UpiTransaction(
                tx_id=(r.get("tx_id") or "").strip(),
                ref_id=(r.get("ref_id") or "").strip(),
                tx_date=parse_date(r.get("date") or "1970-01-01"),
                merchant=(r.get("merchant") or "Unknown").strip(),
                category=(r.get("category") or "Uncategorized").strip(),
                tx_type=(r.get("type") or "DEBIT").strip().upper(),
                status=(r.get("status") or "COMPLETED").strip().upper(),
                amount=parse_amount(r.get("amount") or "0"),
            ))
    return rows


def load_bank_csv(path: Path) -> List[BankSettlement]:
    rows: List[BankSettlement] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append(BankSettlement(
                bank_id=(r.get("bank_id") or "").strip(),
                ref_id=(r.get("ref_id") or "").strip(),
                tx_date=parse_date(r.get("date") or "1970-01-01"),
                status=(r.get("status") or "").strip().upper(),
                amount=parse_amount(r.get("amount") or "0"),
            ))
    return rows
