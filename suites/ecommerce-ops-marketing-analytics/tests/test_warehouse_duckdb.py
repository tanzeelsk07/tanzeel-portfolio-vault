"""Tests for SQLite WAL + DuckDB analytical warehouse and synthetic generators."""

from __future__ import annotations

from pathlib import Path

import pytest

from ecom_ops.exceptions import WarehouseError
from ecom_ops.generator import (
    generate_compliance_cases,
    generate_journeys,
    generate_orders,
    generate_tickets,
)
from ecom_ops.warehouse import OpsWarehouse

ROOT = Path(__file__).resolve().parents[1]


def test_duckdb_warehouse_models(tmp_path: Path) -> None:
    with pytest.raises(WarehouseError):
        OpsWarehouse(tmp_path / "x.db", migrations_dir=tmp_path / "missing")

    wh = OpsWarehouse(tmp_path / "wh.db", migrations_dir=ROOT / "migrations", sql_dir=ROOT / "sql")
    # Run empty-table queries cleanly first.
    assert wh.run_duckdb_analytics("cohort_retention") == []
    assert wh.run_duckdb_analytics("multi_touch_attribution") == []

    orders = generate_orders(90, seed=1)
    journeys = generate_journeys(40, seed=1)
    wh.insert_orders(orders)
    tps = [
        {"journey_id": j["journey_id"], "touch_order": i, "channel": tp["channel"], "days_before_conversion": tp["days_before_conversion"], "conversion_revenue_inr": j["conversion_revenue_inr"]}
        for j in journeys
        for i, tp in enumerate(j["touchpoints"])
    ]
    wh.insert_touchpoints(tps)
    assert wh.stats()["orders"] == 90
    assert len(wh.run_duckdb_analytics("cohort_retention")) >= 1
    assert len(wh.run_duckdb_analytics("rfm_segmentation")) >= 1
    assert len(wh.run_duckdb_analytics("unit_economics")) >= 1
    assert len(wh.run_duckdb_analytics("multi_touch_attribution")) >= 1

    with pytest.raises(WarehouseError):
        wh.run_duckdb_analytics("bad_model")
    with pytest.raises(WarehouseError):
        OpsWarehouse(tmp_path / "wh2.db", migrations_dir=ROOT / "migrations", sql_dir=tmp_path / "no_sql").run_duckdb_analytics("cohort_retention")

    assert len(generate_tickets(20)) == 20
    comp = generate_compliance_cases()
    assert len(comp["refund_cases"]) >= 6 and len(comp["copy_cases"]) >= 4
