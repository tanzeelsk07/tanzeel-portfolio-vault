"""Shared FastAPI dependency providers."""

from __future__ import annotations

from fastapi import Request

from ..config import Settings
from ..storage.duckdb_warehouse import DuckDBWarehouse
from ..storage.sqlite_ledger import SqliteLedger


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_ledger(request: Request) -> SqliteLedger:
    ledger: SqliteLedger = request.app.state.ledger
    return ledger


def get_warehouse(request: Request) -> DuckDBWarehouse:
    settings: Settings = request.app.state.settings
    artifacts = settings.artifacts_dir
    upi_pq = artifacts / "upi_transactions.parquet"
    bank_pq = artifacts / "bank_settlements.parquet"
    return DuckDBWarehouse(
        sqlite_path=settings.ledger_db_path,
        upi_parquet=upi_pq if upi_pq.is_file() else None,
        bank_parquet=bank_pq if bank_pq.is_file() else None,
    )
