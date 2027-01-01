"""upi-expense-reconciler: Indian UPI & multi-bank settlement reconciliation platform."""

from __future__ import annotations

from .config import Settings, get_settings
from .engine.matcher import ReconciliationEngine
from .models import BankSettlement, Finding, ReconciliationReport, UpiTransaction
from .rules import reconcile

__version__ = "3.0.0"

__all__ = [
    "BankSettlement",
    "Finding",
    "ReconciliationEngine",
    "ReconciliationReport",
    "Settings",
    "UpiTransaction",
    "__version__",
    "get_settings",
    "reconcile",
]
