"""SQLite WAL transactional audit store with versioned SQL migrations and trend queries."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..exceptions import AuditNotFoundError, StorageError
from ..schemas import AuditHistoryItem, AuditResponse, ComplianceTrendPoint


class AuditStore:
    """Thread-safe SQLite WAL repository storing audit runs, claim verdicts, and policy violations."""

    def __init__(self, db_path: Path, migrations_dir: Path | None = None) -> None:
        self.db_path = db_path
        self.migrations_dir = migrations_dir or (Path(__file__).resolve().parents[3] / "migrations")
        self._lock = threading.Lock()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._apply_migrations()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _apply_migrations(self) -> None:
        if not self.migrations_dir.is_dir():
            raise StorageError(f"Migrations directory missing: {self.migrations_dir}")
        with self._lock, self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations "
                "(version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL)"
            )
            applied = {int(row["version"]) for row in conn.execute("SELECT version FROM schema_migrations")}
            for sql_file in sorted(self.migrations_dir.glob("*.sql")):
                prefix = sql_file.name.split("_", 1)[0]
                if not prefix.isdigit():
                    continue
                version = int(prefix)
                if version in applied:
                    continue
                script = sql_file.read_text(encoding="utf-8")
                conn.executescript(script)
                conn.execute(
                    "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                    (version, sql_file.name, datetime.now(UTC).isoformat()),
                )
            conn.commit()

    def save_audit(self, result: AuditResponse) -> None:
        """Persist one AuditResponse idempotently (upsert by audit_id)."""
        s = result.summary
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO audit_runs (
                    audit_id, created_at, language, detected_source_language, policy_packs_json,
                    document_ref, total_claims, supported, weak, flagged, blocked, grounded_pct,
                    policy_blocks, policy_warnings, policy_infos, fabricated_citations,
                    compliance_status, processing_ms, response_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.audit_id,
                    result.created_at,
                    result.language.value,
                    result.detected_source_language.value,
                    json.dumps(result.policy_packs),
                    result.document_ref,
                    s.total_claims,
                    s.supported,
                    s.weak,
                    s.flagged,
                    s.blocked,
                    s.grounded_pct,
                    s.policy_blocks,
                    s.policy_warnings,
                    s.policy_infos,
                    s.fabricated_citations,
                    s.compliance_status,
                    result.processing_ms,
                    result.model_dump_json(),
                ),
            )
            conn.execute("DELETE FROM claim_verdicts WHERE audit_id = ?", (result.audit_id,))
            conn.executemany(
                """
                INSERT INTO claim_verdicts (
                    audit_id, claim_index, verdict, language, combined_score,
                    lexical_overlap, cosine_similarity, bm25_score, ngram_overlap,
                    claim_text, evidence_clause, reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        result.audit_id,
                        c.index,
                        c.verdict.value,
                        c.language.value,
                        c.combined_score,
                        c.lexical_overlap,
                        c.cosine_similarity,
                        c.bm25_score,
                        c.ngram_overlap,
                        c.claim,
                        c.evidence_clause,
                        c.reason,
                    )
                    for c in result.claims
                ],
            )
            conn.execute("DELETE FROM policy_violations WHERE audit_id = ?", (result.audit_id,))
            conn.executemany(
                """
                INSERT INTO policy_violations (
                    audit_id, pack_id, rule_id, severity, category, matched_text, claim_index, message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        result.audit_id,
                        v.pack_id,
                        v.rule_id,
                        v.severity.value,
                        v.category,
                        v.matched_text,
                        v.claim_index,
                        v.message,
                    )
                    for v in result.policy_violations
                ],
            )
            conn.commit()

    def get_audit(self, audit_id: str) -> AuditResponse:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT response_json FROM audit_runs WHERE audit_id = ?", (audit_id,)).fetchone()
        if row is None:
            raise AuditNotFoundError(f"Audit run {audit_id!r} not found.")
        return AuditResponse.model_validate_json(str(row["response_json"]))

    def list_history(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        language: str | None = None,
        status: str | None = None,
    ) -> list[AuditHistoryItem]:
        clauses: list[str] = []
        params: list[Any] = []
        if language:
            clauses.append("language = ?")
            params.append(language)
        if status:
            clauses.append("compliance_status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            "SELECT audit_id, created_at, language, document_ref, total_claims, supported, "
            "flagged, grounded_pct, policy_blocks, policy_warnings, compliance_status "
            f"FROM audit_runs {where} ORDER BY created_at DESC LIMIT ? OFFSET ?"
        )
        params.extend([max(1, min(500, limit)), max(0, offset)])
        with self._lock, self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [
            AuditHistoryItem(
                audit_id=str(r["audit_id"]),
                created_at=str(r["created_at"]),
                language=str(r["language"]),
                document_ref=str(r["document_ref"]),
                total_claims=int(r["total_claims"]),
                supported=int(r["supported"]),
                flagged=int(r["flagged"]),
                grounded_pct=float(r["grounded_pct"]),
                policy_blocks=int(r["policy_blocks"]),
                policy_warnings=int(r["policy_warnings"]),
                compliance_status=str(r["compliance_status"]),
            )
            for r in rows
        ]

    def get_trends(self, *, days: int = 30) -> list[ComplianceTrendPoint]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT day, language, runs, avg_grounded_pct, total_blocks, total_warnings "
                "FROM v_daily_compliance_trends LIMIT ?",
                (max(1, min(365, days * 4)),),
            ).fetchall()
        return [
            ComplianceTrendPoint(
                day=str(r["day"]),
                language=str(r["language"]),
                runs=int(r["runs"]),
                avg_grounded_pct=float(r["avg_grounded_pct"]),
                total_blocks=int(r["total_blocks"]),
                total_warnings=int(r["total_warnings"]),
            )
            for r in rows
        ]

    def count_runs(self) -> int:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM audit_runs").fetchone()
        return int(row["cnt"]) if row is not None else 0
