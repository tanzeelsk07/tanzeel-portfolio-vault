"""Transactional SQLite ledger with idempotent batch imports and pagination."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..exceptions import AnomalyNotFoundError, BatchNotFoundError
from ..models import BankSettlement, ReconciliationReport, UpiTransaction
from ..schemas import QuarantineRow
from .migrations import apply_migrations


class SqliteLedger:
    """Manages durable SQLite persistence, batch audit logs, and anomaly drill-down."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            apply_migrations(conn)

    def ping(self) -> bool:
        with self._connect() as conn:
            val = conn.execute("SELECT 1").fetchone()
            return bool(val and val[0] == 1)

    def save_batch(
        self,
        upi_rows: list[UpiTransaction],
        bank_rows: list[BankSettlement],
        report: ReconciliationReport,
        *,
        quarantined: list[QuarantineRow] | None = None,
        replace_existing: bool = True,
    ) -> str:
        """Persist a reconciliation batch atomically and idempotently by batch_id."""
        batch_id = report.batch_id or "default"
        now_iso = datetime.now(UTC).isoformat()
        s = report.summary
        with self._connect() as conn:
            if not replace_existing:
                exists = conn.execute(
                    "SELECT 1 FROM reconciliation_batches WHERE batch_id = ?",
                    (batch_id,),
                ).fetchone()
                if exists:
                    return batch_id

            conn.executemany(
                """
                INSERT OR REPLACE INTO upi_tx (
                    tx_id, ref_id, tx_date, month, merchant, vpa, category,
                    tx_type, status, amount, institution, currency
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        t.tx_id,
                        t.ref_id,
                        t.tx_date.strftime("%Y-%m-%d %H:%M:%S"),
                        t.month,
                        t.merchant,
                        t.vpa,
                        t.category,
                        t.tx_type,
                        t.status,
                        float(t.amount),
                        t.institution,
                        t.currency,
                    )
                    for t in upi_rows
                ],
            )
            conn.executemany(
                """
                INSERT OR REPLACE INTO bank_tx (
                    bank_id, ref_id, tx_date, status, amount, institution,
                    narration, merchant_hint, currency
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        b.bank_id,
                        b.ref_id,
                        b.tx_date.strftime("%Y-%m-%d %H:%M:%S"),
                        b.status,
                        float(b.amount),
                        b.institution,
                        b.narration,
                        b.merchant_hint,
                        b.currency,
                    )
                    for b in bank_rows
                ],
            )

            conn.execute("DELETE FROM findings WHERE batch_id = ?", (batch_id,))
            conn.execute("DELETE FROM match_links WHERE batch_id = ?", (batch_id,))
            conn.execute("DELETE FROM quarantine_rows WHERE batch_id = ?", (batch_id,))

            conn.executemany(
                """
                INSERT INTO findings (
                    finding_id, batch_id, code, severity, stage, tx_id, ref_id,
                    detail, risk_score, reason_codes, recommended_action,
                    amount_delta, matched_ids
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        f.finding_id,
                        batch_id,
                        f.code,
                        f.severity,
                        f.stage,
                        f.tx_id,
                        f.ref_id,
                        f.detail,
                        int(f.risk_score),
                        json.dumps(list(f.reason_codes)),
                        f.recommended_action,
                        float(f.amount_delta),
                        json.dumps(list(f.matched_ids)),
                    )
                    for f in report.findings
                ],
            )
            conn.executemany(
                """
                INSERT INTO match_links (
                    batch_id, match_type, confidence, upi_tx_ids, bank_ids,
                    ref_ids, amount_upi, amount_bank, settlement_lag_hours, note
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        batch_id,
                        m.match_type,
                        float(m.confidence),
                        json.dumps(list(m.upi_tx_ids)),
                        json.dumps(list(m.bank_ids)),
                        json.dumps(list(m.ref_ids)),
                        float(m.amount_upi),
                        float(m.amount_bank),
                        m.settlement_lag_hours,
                        m.note,
                    )
                    for m in report.match_links
                ],
            )
            if quarantined:
                conn.executemany(
                    """
                    INSERT INTO quarantine_rows (batch_id, row_number, institution, reason, raw_snippet)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (batch_id, q.row_number, q.institution, q.reason, q.raw_snippet)
                        for q in quarantined
                    ],
                )
            conn.execute(
                """
                INSERT OR REPLACE INTO reconciliation_batches (
                    batch_id, batch_label, created_at, upi_rows, bank_rows,
                    clean_matches, fuzzy_matches, split_matches, refund_pairs,
                    findings_count, gross_spend, total_refunds, net_spend,
                    match_rate, sla_breach_count, avg_settlement_lag_hours,
                    p95_settlement_lag_hours, processing_ms,
                    summary_json, monthly_json, category_json, anomaly_json, stage_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    batch_id,
                    report.batch_label,
                    now_iso,
                    int(str(s.get("upi_rows", 0))),
                    int(str(s.get("bank_rows", 0))),
                    int(str(s.get("clean_matches", 0))),
                    int(str(s.get("fuzzy_matches", 0))),
                    int(str(s.get("split_matches", 0))),
                    int(str(s.get("refund_pairs", 0))),
                    int(str(s.get("findings_count", 0))),
                    float(str(s.get("gross_spend", 0.0))),
                    float(str(s.get("total_refunds", 0.0))),
                    float(str(s.get("net_spend", 0.0))),
                    float(str(s.get("match_rate", 0.0))),
                    int(str(s.get("sla_breach_count", 0))),
                    float(str(s["avg_settlement_lag_hours"])) if s.get("avg_settlement_lag_hours") is not None else None,
                    float(str(s["p95_settlement_lag_hours"])) if s.get("p95_settlement_lag_hours") is not None else None,
                    float(str(s.get("processing_ms", 0.0))),
                    json.dumps(report.summary),
                    json.dumps(report.monthly_totals),
                    json.dumps(report.category_totals),
                    json.dumps(report.anomaly_counts),
                    json.dumps(report.stage_counts),
                ),
            )
            conn.commit()
        return batch_id

    def list_batches(self, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT batch_id, batch_label, created_at, upi_rows, bank_rows,
                       clean_matches, findings_count, gross_spend, total_refunds,
                       net_spend, match_rate, sla_breach_count
                FROM reconciliation_batches
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_batch(self, batch_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM reconciliation_batches WHERE batch_id = ?",
                (batch_id,),
            ).fetchone()
            if row is None:
                raise BatchNotFoundError(f"Batch not found: {batch_id}")
            findings_rows = conn.execute(
                "SELECT * FROM findings WHERE batch_id = ? ORDER BY risk_score DESC, id ASC",
                (batch_id,),
            ).fetchall()
            match_rows = conn.execute(
                "SELECT * FROM match_links WHERE batch_id = ? ORDER BY id ASC LIMIT 500",
                (batch_id,),
            ).fetchall()
            return {
                "batch_id": row["batch_id"],
                "batch_label": row["batch_label"],
                "created_at": row["created_at"],
                "summary": json.loads(row["summary_json"]),
                "monthly_totals": json.loads(row["monthly_json"]),
                "category_totals": json.loads(row["category_json"]),
                "anomaly_counts": json.loads(row["anomaly_json"]),
                "stage_counts": json.loads(row["stage_json"]),
                "findings": [self._row_to_finding(r) for r in findings_rows],
                "match_links": [self._row_to_match(r) for r in match_rows],
            }

    def list_anomalies(
        self,
        *,
        batch_id: str | None = None,
        code: str | None = None,
        severity: str | None = None,
        min_risk: int = 0,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        clauses: list[str] = ["risk_score >= ?"]
        params: list[Any] = [min_risk]
        if batch_id:
            clauses.append("batch_id = ?")
            params.append(batch_id)
        if code:
            clauses.append("code = ?")
            params.append(code.upper())
        if severity:
            clauses.append("severity = ?")
            params.append(severity.upper())
        where_sql = " AND ".join(clauses)
        with self._connect() as conn:
            total = int(conn.execute(f"SELECT COUNT(*) FROM findings WHERE {where_sql}", params).fetchone()[0])
            rows = conn.execute(
                f"SELECT * FROM findings WHERE {where_sql} ORDER BY risk_score DESC, id ASC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            return {"total": total, "limit": limit, "offset": offset, "items": [self._row_to_finding(r) for r in rows]}

    def get_anomaly(self, finding_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM findings WHERE finding_id = ? ORDER BY id DESC LIMIT 1",
                (finding_id,),
            ).fetchone()
            if row is None:
                raise AnomalyNotFoundError(f"Anomaly not found: {finding_id}")
            result = self._row_to_finding(row)
            upi = conn.execute("SELECT * FROM upi_tx WHERE tx_id = ?", (row["tx_id"],)).fetchone()
            bank = conn.execute("SELECT * FROM bank_tx WHERE ref_id = ?", (row["ref_id"],)).fetchone()
            result["upi_record"] = dict(upi) if upi else None
            result["bank_record"] = dict(bank) if bank else None
            return result

    def query_view(self, view_name: str) -> list[dict[str, Any]]:
        allowed = {"v_open_anomalies", "v_monthly_net", "v_merchant_cohorts"}
        if view_name not in allowed:
            raise ValueError(f"Disallowed view name: {view_name}")
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(f"SELECT * FROM {view_name}").fetchall()]

    @staticmethod
    def _row_to_finding(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "finding_id": row["finding_id"],
            "batch_id": row["batch_id"],
            "code": row["code"],
            "severity": row["severity"],
            "stage": row["stage"],
            "tx_id": row["tx_id"],
            "ref_id": row["ref_id"],
            "detail": row["detail"],
            "risk_score": row["risk_score"],
            "reason_codes": json.loads(row["reason_codes"]),
            "recommended_action": row["recommended_action"],
            "amount_delta": row["amount_delta"],
            "matched_ids": json.loads(row["matched_ids"]),
        }

    @staticmethod
    def _row_to_match(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "match_type": row["match_type"],
            "confidence": row["confidence"],
            "upi_tx_ids": json.loads(row["upi_tx_ids"]),
            "bank_ids": json.loads(row["bank_ids"]),
            "ref_ids": json.loads(row["ref_ids"]),
            "amount_upi": row["amount_upi"],
            "amount_bank": row["amount_bank"],
            "settlement_lag_hours": row["settlement_lag_hours"],
            "note": row["note"],
        }


def save_to_sqlite(
    db_path: Path,
    upi_rows: list[UpiTransaction],
    bank_rows: list[BankSettlement],
    report: ReconciliationReport,
) -> None:
    """Backward-compatible helper writing a full batch + views into SQLite."""
    ledger = SqliteLedger(db_path)
    # Preserve clean single-batch view counts matching v2.x tests by resetting findings
    with ledger._connect() as conn:
        conn.execute("DELETE FROM upi_tx")
        conn.execute("DELETE FROM bank_tx")
        conn.execute("DELETE FROM findings")
        conn.execute("DELETE FROM match_links")
        conn.commit()
    ledger.save_batch(upi_rows, bank_rows, report, replace_existing=True)
