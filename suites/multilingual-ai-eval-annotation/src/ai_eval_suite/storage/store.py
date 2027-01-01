"""SQLite WAL transactional annotation store with versioned migrations and RLHF exporters."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
from pathlib import Path
from typing import Any

from ..exceptions import StorageError
from ..schemas import CodeGradeResponse, PairwiseOutcome, PairwiseVoteInput, RubricScoreResponse

_DEFAULT_MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "migrations"


class AnnotationStore:
    """Thread-safe local SQLite WAL store for RLHF ratings, pairwise votes, and coding reports."""

    def __init__(self, db_path: Path, migrations_dir: Path | None = None) -> None:
        self.db_path = db_path
        self.migrations_dir = migrations_dir or _DEFAULT_MIGRATIONS_DIR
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
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT (datetime('now')))"
            )
            applied = {int(row["version"]) for row in conn.execute("SELECT version FROM schema_migrations")}
            for path in sorted(self.migrations_dir.glob("*.sql")):
                ver = int(path.name.split("_", 1)[0])
                if ver in applied:
                    continue
                conn.executescript(path.read_text(encoding="utf-8"))
                conn.execute("INSERT OR IGNORE INTO schema_migrations (version) VALUES (?)", (ver,))

    def save_rubric_rating(
        self,
        res: RubricScoreResponse,
        scores: dict[str, int],
        *,
        language: str,
        dwell_time_s: float,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO rubric_ratings (
                  task_id, annotator_id, rubric_name, scores_json, weighted_score,
                  normalized_score, passed_safety_gates, speeding_alert, language, dwell_time_s
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id, annotator_id, rubric_name) DO UPDATE SET
                  scores_json=excluded.scores_json,
                  weighted_score=excluded.weighted_score,
                  normalized_score=excluded.normalized_score,
                  passed_safety_gates=excluded.passed_safety_gates,
                  speeding_alert=excluded.speeding_alert,
                  language=excluded.language,
                  dwell_time_s=excluded.dwell_time_s
                """,
                (
                    res.task_id,
                    res.annotator_id,
                    res.rubric_name,
                    json.dumps(scores),
                    res.weighted_score,
                    res.normalized_score,
                    int(res.passed_safety_gates),
                    int(res.speeding_alert),
                    language,
                    dwell_time_s,
                ),
            )

    def save_pairwise_vote(self, vote: PairwiseVoteInput) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pairwise_votes (
                  task_id, annotator_id, model_a, model_b, outcome, confidence, language, dwell_time_s
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id, annotator_id, model_a, model_b) DO UPDATE SET
                  outcome=excluded.outcome,
                  confidence=excluded.confidence,
                  language=excluded.language,
                  dwell_time_s=excluded.dwell_time_s
                """,
                (
                    vote.task_id,
                    vote.annotator_id,
                    vote.model_a,
                    vote.model_b,
                    vote.outcome.value,
                    vote.confidence,
                    vote.language,
                    vote.dwell_time_s,
                ),
            )

    def save_coding_report(self, rep: CodeGradeResponse) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO coding_reports (submission_id, language, passed, score, cyclomatic_complexity, findings_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    rep.submission_id,
                    rep.language,
                    int(rep.passed),
                    rep.score,
                    rep.cyclomatic_complexity,
                    json.dumps([f.model_dump() for f in rep.findings]),
                ),
            )

    def list_pairwise_votes(self) -> list[PairwiseVoteInput]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT task_id, annotator_id, model_a, model_b, outcome, confidence, language, dwell_time_s FROM pairwise_votes ORDER BY id ASC"
            ).fetchall()
        return [
            PairwiseVoteInput(
                task_id=str(r["task_id"]),
                annotator_id=str(r["annotator_id"]),
                model_a=str(r["model_a"]),
                model_b=str(r["model_b"]),
                outcome=PairwiseOutcome(str(r["outcome"])),
                confidence=float(r["confidence"]),
                language=str(r["language"]),
                dwell_time_s=float(r["dwell_time_s"]),
            )
            for r in rows
        ]

    def get_annotator_health(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM v_annotator_health ORDER BY annotator_id").fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict[str, int]:
        with self._connect() as conn:
            return {
                "rubric_ratings": int(conn.execute("SELECT COUNT(*) FROM rubric_ratings").fetchone()[0]),
                "pairwise_votes": int(conn.execute("SELECT COUNT(*) FROM pairwise_votes").fetchone()[0]),
                "coding_reports": int(conn.execute("SELECT COUNT(*) FROM coding_reports").fetchone()[0]),
            }

    def export_dataset(self, dataset: str, fmt: str = "jsonl") -> str:
        table_map = {
            "ratings": "SELECT task_id, annotator_id, rubric_name, weighted_score, normalized_score, passed_safety_gates, speeding_alert, language, dwell_time_s FROM rubric_ratings ORDER BY id",
            "pairwise": "SELECT task_id, annotator_id, model_a, model_b, outcome, confidence, language, dwell_time_s FROM pairwise_votes ORDER BY id",
            "coding": "SELECT submission_id, language, passed, score, cyclomatic_complexity FROM coding_reports ORDER BY id",
        }
        if dataset not in table_map:
            raise StorageError(f"Unknown dataset {dataset!r}; expected ratings, pairwise, or coding.")
        with self._connect() as conn:
            rows = [dict(r) for r in conn.execute(table_map[dataset]).fetchall()]

        if fmt == "jsonl":
            return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + ("\n" if rows else "")
        if fmt == "csv":
            buf = io.StringIO()
            fieldnames = list(rows[0].keys()) if rows else []
            writer = csv.DictWriter(buf, fieldnames=fieldnames)
            if fieldnames:
                writer.writeheader()
                writer.writerows(rows)
            return buf.getvalue()
        raise StorageError(f"Unsupported export format {fmt!r}; expected jsonl or csv.")
