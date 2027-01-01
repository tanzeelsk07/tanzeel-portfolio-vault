"""SQLite WAL operational store + DuckDB analytical runner executing sql/*.sql models."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa  # type: ignore[import-untyped]

from ..exceptions import WarehouseError
from ..schemas import RefundCaseResponse, SlaPrediction

_ROOT = Path(__file__).resolve().parents[3]


class OpsWarehouse:
    """Dual SQLite WAL (OLTP) + DuckDB (OLAP) engine for orders, cohorts, RFM, and attribution."""

    def __init__(
        self,
        db_path: Path,
        *,
        migrations_dir: Path | None = None,
        sql_dir: Path | None = None,
    ) -> None:
        self.db_path = db_path
        self.migrations_dir = migrations_dir or (_ROOT / "migrations")
        self.sql_dir = sql_dir or (_ROOT / "sql")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._apply_migrations()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _apply_migrations(self) -> None:
        if not self.migrations_dir.is_dir():
            raise WarehouseError(f"Migrations dir not found: {self.migrations_dir}")
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT (datetime('now')))"
            )
            applied = {int(r["version"]) for r in conn.execute("SELECT version FROM schema_migrations")}
            for path in sorted(self.migrations_dir.glob("*.sql")):
                ver = int(path.name.split("_", 1)[0])
                if ver in applied:
                    continue
                conn.executescript(path.read_text(encoding="utf-8"))
                conn.execute("INSERT OR IGNORE INTO schema_migrations (version) VALUES (?)", (ver,))

    def insert_orders(self, orders: list[dict[str, Any]]) -> None:
        rows = [
            (
                o["order_id"], o["customer_id"], o["order_month"], o["cohort_month"],
                o["channel"], o["gross_revenue_inr"], o["cogs_inr"], o["shipping_inr"],
                o["payment_fee_inr"], o["marketing_spend_inr"], int(o.get("refunded", 0)),
            )
            for o in orders
        ]
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO orders (
                  order_id, customer_id, order_month, cohort_month, channel,
                  gross_revenue_inr, cogs_inr, shipping_inr, payment_fee_inr, marketing_spend_inr, refunded
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                rows,
            )

    def insert_touchpoints(self, touchpoints: list[dict[str, Any]]) -> None:
        rows = [
            (t["journey_id"], int(t["touch_order"]), t["channel"], float(t["days_before_conversion"]), float(t["conversion_revenue_inr"]))
            for t in touchpoints
        ]
        with self._connect() as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO marketing_touchpoints VALUES (?,?,?,?,?)",
                rows,
            )

    def save_sla_prediction(self, pred: SlaPrediction, *, customer_id: str, tier: str, intent: str, order_value_inr: float) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO support_tickets VALUES (?,?,?,?,?,?,?,?,?)",
                (pred.ticket_id, customer_id, tier, intent, "P2", order_value_inr, pred.age_hours, pred.breach_probability, int(pred.escalate)),
            )

    def save_refund_case(self, rep: RefundCaseResponse, *, reason: str, days_since_request: int) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO refund_cases VALUES (?,?,?,?,?,?)",
                (rep.case_id, reason, int(rep.eligible_for_refund), days_since_request, int(rep.sla_compliant), json.dumps(rep.violations)),
            )

    def stats(self) -> dict[str, int]:
        with self._connect() as conn:
            return {
                "orders": int(conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]),
                "support_tickets": int(conn.execute("SELECT COUNT(*) FROM support_tickets").fetchone()[0]),
                "refund_cases": int(conn.execute("SELECT COUNT(*) FROM refund_cases").fetchone()[0]),
                "touchpoints": int(conn.execute("SELECT COUNT(*) FROM marketing_touchpoints").fetchone()[0]),
            }

    def run_duckdb_analytics(self, model_name: str) -> list[dict[str, Any]]:
        """Execute a named DuckDB analytical SQL model against current SQLite data via Arrow."""
        allowed = {"cohort_retention", "rfm_segmentation", "unit_economics", "multi_touch_attribution"}
        if model_name not in allowed:
            raise WarehouseError(f"Unknown analytical model {model_name!r}.")
        sql_path = self.sql_dir / f"{model_name}.sql"
        if not sql_path.is_file():
            raise WarehouseError(f"SQL model file missing: {sql_path}")

        with self._connect() as sconn:
            order_rows = [dict(r) for r in sconn.execute("SELECT * FROM orders").fetchall()]
            tp_rows = [dict(r) for r in sconn.execute("SELECT * FROM marketing_touchpoints").fetchall()]

        dcon = duckdb.connect(":memory:")
        try:
            if order_rows:
                dcon.register("orders", pa.Table.from_pylist(order_rows))
            else:
                dcon.execute(
                    "CREATE TABLE orders (order_id VARCHAR, customer_id VARCHAR, order_month VARCHAR, cohort_month VARCHAR, channel VARCHAR, gross_revenue_inr DOUBLE, cogs_inr DOUBLE, shipping_inr DOUBLE, payment_fee_inr DOUBLE, marketing_spend_inr DOUBLE, refunded INT)"
                )
            if tp_rows:
                dcon.register("touchpoints", pa.Table.from_pylist(tp_rows))
            else:
                dcon.execute(
                    "CREATE TABLE touchpoints (journey_id VARCHAR, touch_order INT, channel VARCHAR, days_before_conversion DOUBLE, conversion_revenue_inr DOUBLE)"
                )
            rel = dcon.execute(sql_path.read_text(encoding="utf-8"))
            cols = [desc[0] for desc in rel.description or []]
            return [dict(zip(cols, row, strict=True)) for row in rel.fetchall()]
        finally:
            dcon.close()
