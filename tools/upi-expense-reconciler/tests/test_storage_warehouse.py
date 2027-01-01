"""Tests for SQL migrations, checksum drift guard, SqliteLedger, and DuckDBWarehouse."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from upi_reconciler.engine import ReconciliationEngine
from upi_reconciler.exceptions import AnomalyNotFoundError, BatchNotFoundError, MigrationError
from upi_reconciler.parsers import parse_bank_file, parse_upi_file
from upi_reconciler.storage import DuckDBWarehouse, SqliteLedger, apply_migrations


def test_migrations_idempotent_and_checksum_guard(tmp_path: Path) -> None:
    mdir = tmp_path / "migs"
    mdir.mkdir()
    mig = mdir / "001_test.sql"
    mig.write_text("CREATE TABLE t_demo (id INTEGER PRIMARY KEY);", encoding="utf-8")

    db = tmp_path / "m.sqlite3"
    with sqlite3.connect(str(db)) as conn:
        assert apply_migrations(conn, mdir) == ["001_test"]
        assert apply_migrations(conn, mdir) == []
        mig.write_text("CREATE TABLE t_demo (id INTEGER PRIMARY KEY, x TEXT);", encoding="utf-8")
        with pytest.raises(MigrationError):
            apply_migrations(conn, mdir)


def test_sqlite_ledger_batch_idempotency_and_drilldown(tmp_ledger: SqliteLedger, data_dir: Path) -> None:
    upi = parse_upi_file(data_dir / "sample_upi.csv").records
    bank = parse_bank_file(data_dir / "sample_bank.csv").records
    rep = ReconciliationEngine().run(upi, bank, batch_label="batch-one")

    assert tmp_ledger.ping() is True
    bid = tmp_ledger.save_batch(upi, bank, rep, replace_existing=False)
    bid2 = tmp_ledger.save_batch(upi, bank, rep, replace_existing=False)
    assert bid == bid2
    assert len(tmp_ledger.list_batches()) == 1

    fetched = tmp_ledger.get_batch(bid)
    assert fetched["batch_label"] == "batch-one"
    assert len(fetched["findings"]) == len(rep.findings)

    anoms = tmp_ledger.list_anomalies(batch_id=bid, severity="CRITICAL")
    assert anoms["total"] >= 1
    first_fid = anoms["items"][0]["finding_id"]
    detail = tmp_ledger.get_anomaly(first_fid)
    assert detail["upi_record"] is not None

    assert len(tmp_ledger.query_view("v_open_anomalies")) >= 1
    with pytest.raises(ValueError):
        tmp_ledger.query_view("sqlite_master")
    with pytest.raises(BatchNotFoundError):
        tmp_ledger.get_batch("missing-id")
    with pytest.raises(AnomalyNotFoundError):
        tmp_ledger.get_anomaly("FND-99999")


def test_duckdb_warehouse_over_sqlite_and_parquet(tmp_path: Path, data_dir: Path) -> None:
    db = tmp_path / "wh.sqlite3"
    ledger = SqliteLedger(db)
    upi = parse_upi_file(data_dir / "sample_upi.csv").records
    bank = parse_bank_file(data_dir / "sample_bank.csv").records
    rep = ReconciliationEngine().run(upi, bank, batch_label="wh-test")
    ledger.save_batch(upi, bank, rep)

    wh = DuckDBWarehouse(sqlite_path=db)
    assert len(wh.cashflow_monthly()) >= 2
    assert len(wh.top_merchants(limit=5)) >= 1
    assert len(wh.category_cohorts()) >= 1
    assert len(wh.bank_sla_percentiles()) >= 1
    assert len(wh.anomaly_cohorts()) >= 1

    # Also test Parquet path
    upi_pq = tmp_path / "u.parquet"
    bank_pq = tmp_path / "b.parquet"
    pq.write_table(
        pa.Table.from_pylist([{"tx_id": t.tx_id, "ref_id": t.ref_id, "tx_date": t.tx_date.isoformat(), "month": t.month, "merchant": t.merchant, "vpa": t.vpa, "category": t.category, "tx_type": t.tx_type, "status": t.status, "amount": t.amount, "institution": t.institution, "currency": "INR"} for t in upi]),
        str(upi_pq),
    )
    pq.write_table(
        pa.Table.from_pylist([{"bank_id": b.bank_id, "ref_id": b.ref_id, "tx_date": b.tx_date.isoformat(), "status": b.status, "amount": b.amount, "institution": b.institution, "narration": "", "merchant_hint": "", "currency": "INR"} for b in bank]),
        str(bank_pq),
    )
    wh_pq = DuckDBWarehouse(upi_parquet=upi_pq, bank_parquet=bank_pq)
    assert len(wh_pq.cashflow_monthly()) >= 2
    # Empty warehouse fallback
    wh_empty = DuckDBWarehouse()
    assert wh_empty.cashflow_monthly() == []
