"""Backward-compatible storage shim delegating to storage.sqlite_ledger."""

from .storage.sqlite_ledger import SqliteLedger, save_to_sqlite

__all__ = ["SqliteLedger", "save_to_sqlite"]
