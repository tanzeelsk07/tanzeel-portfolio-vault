"""Backward-compatible parser shim delegating directly to upi_reconciler.parsers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .models import BankSettlement, UpiTransaction
from .parsers import (
    parse_bank_file,
    parse_inr_amount,
    parse_ist_datetime,
    parse_upi_file,
)


def parse_amount(raw: str) -> float:
    return parse_inr_amount(raw)


def parse_date(raw: str) -> datetime:
    return parse_ist_datetime(raw)


def load_upi_csv(path: Path) -> list[UpiTransaction]:
    return parse_upi_file(path, institution="auto").records


def load_bank_csv(path: Path) -> list[BankSettlement]:
    return parse_bank_file(path, institution="auto").records


__all__ = ["load_bank_csv", "load_upi_csv", "parse_amount", "parse_date"]
