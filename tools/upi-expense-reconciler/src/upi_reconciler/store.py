from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import List
from .models import BankSettlement, ReconciliationReport, UpiTransaction

SCHEMA_SQL = '''
CREATE TABLE IF NOT EXISTS upi_tx (
    tx_id TEXT PRIMARY KEY, ref_id TEXT, tx_date TEXT, merchant TEXT,
    category TEXT, tx_type TEXT, status TEXT, amount REAL
);
CREATE TABLE IF NOT EXISTS bank_tx (
    bank_id TEXT PRIMARY KEY, ref_id TEXT, tx_date TEXT, status TEXT, amount REAL
);
CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT, severity TEXT,
    tx_id TEXT, ref_id TEXT, detail TEXT
);
CREATE VIEW IF NOT EXISTS v_open_anomalies AS
    SELECT severity, code, COUNT(*) AS total FROM findings
    GROUP BY severity, code ORDER BY severity, total DESC;
CREATE VIEW IF NOT EXISTS v_monthly_net AS
    SELECT substr(tx_date, 1, 7) AS month,
           ROUND(SUM(CASE WHEN tx_type='REFUND' THEN -amount ELSE amount END), 2) AS net_amount
    FROM upi_tx WHERE status IN ('COMPLETED','SETTLED','SUCCESS')
    GROUP BY month ORDER BY month;
'''


def save_to_sqlite(db_path: Path, upi_rows: List[UpiTransaction], bank_rows: List[BankSettlement], report: ReconciliationReport) -> None:
    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(SCHEMA_SQL)
        conn.execute("DELETE FROM upi_tx")
        conn.execute("DELETE FROM bank_tx")
        conn.execute("DELETE FROM findings")
        conn.executemany(
            "INSERT INTO upi_tx VALUES (?,?,?,?,?,?,?,?)",
            [(r.tx_id, r.ref_id, r.tx_date.strftime("%Y-%m-%d %H:%M"), r.merchant, r.category, r.tx_type, r.status, r.amount) for r in upi_rows],
        )
        conn.executemany(
            "INSERT INTO bank_tx VALUES (?,?,?,?,?)",
            [(b.bank_id, b.ref_id, b.tx_date.strftime("%Y-%m-%d"), b.status, b.amount) for b in bank_rows],
        )
        conn.executemany(
            "INSERT INTO findings(code, severity, tx_id, ref_id, detail) VALUES (?,?,?,?,?)",
            [(f.code, f.severity, f.tx_id, f.ref_id, f.detail) for f in report.findings],
        )
        conn.commit()
    finally:
        conn.close()
