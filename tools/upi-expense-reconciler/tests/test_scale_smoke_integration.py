"""Optional smoke-artifact integration checks validating generated SQLite/Parquet files."""

from __future__ import annotations

from pathlib import Path

import pytest

from upi_reconciler.storage.duckdb_warehouse import DuckDBWarehouse

ARTIFACTS = Path(__file__).resolve().parent.parent / "artifacts"


@pytest.mark.skipif(not (ARTIFACTS / "upi_transactions.parquet").is_file(), reason="Smoke artifacts not built")
def test_duckdb_queries_smoke_parquet() -> None:
    wh = DuckDBWarehouse(
        sqlite_path=ARTIFACTS / "ledger.sqlite3",
        upi_parquet=ARTIFACTS / "upi_transactions.parquet",
        bank_parquet=ARTIFACTS / "bank_settlements.parquet",
    )
    cf = wh.cashflow_monthly()
    assert len(cf) >= 10
    assert sum(int(r["tx_count"]) for r in cf) == 110_000
    sla = wh.bank_sla_percentiles()
    assert len(sla) == 5
