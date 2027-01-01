"""Backward-compatible functional shim delegating to ReconciliationEngine."""

from __future__ import annotations

from .engine.matcher import PENDING_STATES, SETTLED_STATES, ReconciliationEngine
from .models import BankSettlement, ReconciliationReport, UpiTransaction
from .schemas import ReconciliationConfigSchema


def reconcile(
    upi_rows: list[UpiTransaction],
    bank_rows: list[BankSettlement],
    duplicate_window_minutes: int = 30,
    rounding_tolerance: float = 0.05,
    high_value_threshold: float = 10_000.0,
) -> ReconciliationReport:
    cfg = ReconciliationConfigSchema(
        duplicate_window_minutes=duplicate_window_minutes,
        rounding_tolerance_inr=rounding_tolerance,
        high_value_threshold_inr=high_value_threshold,
        enable_split_matching=False,
        enable_fuzzy_matching=False,
    )
    return ReconciliationEngine(cfg).run(upi_rows, bank_rows)


__all__ = ["PENDING_STATES", "SETTLED_STATES", "reconcile"]
