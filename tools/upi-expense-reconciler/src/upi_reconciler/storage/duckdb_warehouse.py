"""DuckDB analytical warehouse running parameterized SQL queries over SQLite or Parquet."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from ..exceptions import WarehouseError


def _load_duckdb() -> Any:
    try:
        import duckdb

        return duckdb
    except ImportError as exc:
        raise WarehouseError("duckdb package is not installed; install with `pip install '.[analytics]'`.") from exc


class DuckDBWarehouse:
    """Executes analytical OLAP queries (cashflow, merchant spend, cohorts, SLA) via DuckDB."""

    def __init__(self, *, sqlite_path: Path | None = None, upi_parquet: Path | None = None, bank_parquet: Path | None = None) -> None:
        self.sqlite_path = sqlite_path
        self.upi_parquet = upi_parquet
        self.bank_parquet = bank_parquet

    def _query_rows(self, sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
        duckdb = _load_duckdb()
        con = duckdb.connect(":memory:")
        try:
            self._register_sources(con)
            cursor = con.execute(sql, params or [])
            cols = [desc[0] for desc in cursor.description]
            return [dict(zip(cols, row, strict=False)) for row in cursor.fetchall()]
        finally:
            con.close()

    def _register_sources(self, con: Any) -> None:
        import pyarrow as pa

        if self.upi_parquet and self.upi_parquet.is_file():
            escaped_upi = str(self.upi_parquet.resolve()).replace("'", "''")
            con.execute(f"CREATE VIEW upi_tx AS SELECT * FROM read_parquet('{escaped_upi}')")
        elif self.sqlite_path and self.sqlite_path.is_file():
            with sqlite3.connect(str(self.sqlite_path)) as sconn:
                sconn.row_factory = sqlite3.Row
                rows = [dict(r) for r in sconn.execute("SELECT * FROM upi_tx").fetchall()]
            if rows:
                con.register("upi_tx", pa.Table.from_pylist(rows))
            else:
                con.execute(
                    "CREATE TABLE upi_tx (tx_id VARCHAR, ref_id VARCHAR, tx_date VARCHAR, month VARCHAR, merchant VARCHAR, vpa VARCHAR, category VARCHAR, tx_type VARCHAR, status VARCHAR, amount DOUBLE, institution VARCHAR, currency VARCHAR)"
                )
        else:
            con.execute(
                "CREATE TABLE upi_tx (tx_id VARCHAR, ref_id VARCHAR, tx_date VARCHAR, month VARCHAR, merchant VARCHAR, vpa VARCHAR, category VARCHAR, tx_type VARCHAR, status VARCHAR, amount DOUBLE, institution VARCHAR, currency VARCHAR)"
            )

        if self.bank_parquet and self.bank_parquet.is_file():
            escaped_bank = str(self.bank_parquet.resolve()).replace("'", "''")
            con.execute(f"CREATE VIEW bank_tx AS SELECT * FROM read_parquet('{escaped_bank}')")
        elif self.sqlite_path and self.sqlite_path.is_file():
            with sqlite3.connect(str(self.sqlite_path)) as sconn:
                sconn.row_factory = sqlite3.Row
                rows = [dict(r) for r in sconn.execute("SELECT * FROM bank_tx").fetchall()]
            if rows:
                con.register("bank_tx", pa.Table.from_pylist(rows))
            else:
                con.execute(
                    "CREATE TABLE bank_tx (bank_id VARCHAR, ref_id VARCHAR, tx_date VARCHAR, status VARCHAR, amount DOUBLE, institution VARCHAR, narration VARCHAR, merchant_hint VARCHAR, currency VARCHAR)"
                )
        else:
            con.execute(
                "CREATE TABLE bank_tx (bank_id VARCHAR, ref_id VARCHAR, tx_date VARCHAR, status VARCHAR, amount DOUBLE, institution VARCHAR, narration VARCHAR, merchant_hint VARCHAR, currency VARCHAR)"
            )

        if self.sqlite_path and self.sqlite_path.is_file():
            with sqlite3.connect(str(self.sqlite_path)) as sconn:
                sconn.row_factory = sqlite3.Row
                frows = [dict(r) for r in sconn.execute("SELECT * FROM findings").fetchall()]
            if frows:
                con.register("findings", pa.Table.from_pylist(frows))
            else:
                con.execute(
                    "CREATE TABLE findings (id BIGINT, finding_id VARCHAR, batch_id VARCHAR, code VARCHAR, severity VARCHAR, stage VARCHAR, tx_id VARCHAR, ref_id VARCHAR, detail VARCHAR, risk_score BIGINT, reason_codes VARCHAR, recommended_action VARCHAR, amount_delta DOUBLE, matched_ids VARCHAR)"
                )
        else:
            con.execute(
                "CREATE TABLE findings (id BIGINT, finding_id VARCHAR, batch_id VARCHAR, code VARCHAR, severity VARCHAR, stage VARCHAR, tx_id VARCHAR, ref_id VARCHAR, detail VARCHAR, risk_score BIGINT, reason_codes VARCHAR, recommended_action VARCHAR, amount_delta DOUBLE, matched_ids VARCHAR)"
            )

    def cashflow_monthly(self) -> list[dict[str, Any]]:
        return self._query_rows(
            """
            SELECT
                month,
                ROUND(SUM(CASE WHEN tx_type IN ('REFUND','CHARGEBACK','REVERSAL') THEN 0 ELSE amount END), 2) AS gross_inr,
                ROUND(SUM(CASE WHEN tx_type IN ('REFUND','CHARGEBACK','REVERSAL') THEN amount ELSE 0 END), 2) AS refund_inr,
                ROUND(SUM(CASE WHEN tx_type IN ('REFUND','CHARGEBACK','REVERSAL') THEN -amount ELSE amount END), 2) AS net_inr,
                COUNT(*) AS tx_count
            FROM upi_tx
            WHERE status IN ('COMPLETED', 'SETTLED', 'SUCCESS')
            GROUP BY month
            ORDER BY month
            """
        )

    def top_merchants(self, *, limit: int = 20) -> list[dict[str, Any]]:
        return self._query_rows(
            """
            SELECT
                merchant,
                category,
                COUNT(*) AS tx_count,
                ROUND(SUM(amount), 2) AS total_inr,
                ROUND(AVG(amount), 2) AS avg_ticket_inr,
                ROUND(MAX(amount), 2) AS max_ticket_inr
            FROM upi_tx
            WHERE status IN ('COMPLETED', 'SETTLED', 'SUCCESS') AND tx_type = 'DEBIT'
            GROUP BY merchant, category
            ORDER BY total_inr DESC
            LIMIT ?
            """,
            [limit],
        )

    def category_cohorts(self) -> list[dict[str, Any]]:
        return self._query_rows(
            """
            SELECT
                month,
                category,
                COUNT(*) AS tx_count,
                ROUND(SUM(amount), 2) AS spend_inr
            FROM upi_tx
            WHERE status IN ('COMPLETED', 'SETTLED', 'SUCCESS') AND tx_type = 'DEBIT'
            GROUP BY month, category
            ORDER BY month, spend_inr DESC
            """
        )

    def bank_sla_percentiles(self) -> list[dict[str, Any]]:
        return self._query_rows(
            """
            SELECT
                b.institution,
                COUNT(*) AS matched_tx,
                ROUND(AVG(GREATEST(0.0, epoch(CAST(b.tx_date AS TIMESTAMP)) - epoch(CAST(u.tx_date AS TIMESTAMP))) / 3600.0), 2) AS avg_lag_hours,
                ROUND(quantile_cont(GREATEST(0.0, epoch(CAST(b.tx_date AS TIMESTAMP)) - epoch(CAST(u.tx_date AS TIMESTAMP))) / 3600.0, 0.95), 2) AS p95_lag_hours
            FROM upi_tx u
            JOIN bank_tx b ON u.ref_id = b.ref_id
            WHERE b.status IN ('COMPLETED', 'SETTLED', 'SUCCESS')
            GROUP BY b.institution
            ORDER BY p95_lag_hours DESC
            """
        )

    def anomaly_cohorts(self) -> list[dict[str, Any]]:
        return self._query_rows(
            """
            SELECT
                code,
                severity,
                stage,
                COUNT(*) AS total,
                ROUND(AVG(risk_score), 1) AS avg_risk_score,
                ROUND(SUM(amount_delta), 2) AS total_delta_inr
            FROM findings
            GROUP BY code, severity, stage
            ORDER BY total DESC, avg_risk_score DESC
            """
        )
