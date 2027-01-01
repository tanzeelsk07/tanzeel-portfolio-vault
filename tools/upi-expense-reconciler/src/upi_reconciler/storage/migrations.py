"""Versioned SQLite migration runner with SHA-256 checksum validation."""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from ..exceptions import MigrationError


def default_migrations_dir() -> Path:
    return Path(__file__).resolve().parents[3] / "migrations"


def apply_migrations(conn: sqlite3.Connection, migrations_dir: Path | None = None) -> list[str]:
    """Apply pending *.sql migrations inside transactions and verify checksums."""
    mdir = migrations_dir or default_migrations_dir()
    if not mdir.is_dir():
        raise MigrationError(f"Migrations directory not found: {mdir}")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            checksum TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )
    applied_rows = conn.execute("SELECT version, checksum FROM schema_migrations").fetchall()
    applied: dict[str, str] = {str(r[0]): str(r[1]) for r in applied_rows}
    newly_applied: list[str] = []

    for sql_file in sorted(mdir.glob("*.sql")):
        version = sql_file.stem
        sql_text = sql_file.read_text(encoding="utf-8")
        checksum = hashlib.sha256(sql_text.encode("utf-8")).hexdigest()
        if version in applied:
            if applied[version] != checksum:
                raise MigrationError(
                    f"Migration checksum drift detected for {version}: "
                    f"recorded={applied[version][:12]} disk={checksum[:12]}"
                )
            continue
        conn.executescript(sql_text)
        conn.execute(
            "INSERT INTO schema_migrations (version, checksum, applied_at) VALUES (?, ?, ?)",
            (version, checksum, datetime.now(UTC).isoformat()),
        )
        newly_applied.append(version)
    conn.commit()
    return newly_applied
