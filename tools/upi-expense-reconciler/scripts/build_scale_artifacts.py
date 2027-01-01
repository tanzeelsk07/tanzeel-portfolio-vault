#!/usr/bin/env python3
"""Deterministic scale artifact builder for SQLite + DuckDB + Parquet + JSONL benchmarks.

Profiles (all written strictly inside gitignored ``artifacts/``):
  - smoke:      110,000 paired rows (~55–85 MB total across SQLite, DuckDB, Parquet, JSONL)
  - standard:   900,000 paired rows (~500–850 MB total)
  - enterprise: 3,050,000 paired rows (~1.5–2.4 GB total)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sqlite3
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from upi_reconciler.generator import BANKS, MERCHANTS, UPI_APPS  # noqa: E402
from upi_reconciler.storage.migrations import apply_migrations  # noqa: E402

PROFILES: dict[str, dict[str, Any]] = {
    "smoke": {
        "rows": 110_000,
        "chunk": 22_000,
        "target_range_mb": "50-100 MB",
        "est_sqlite_mb": 42.0,
        "est_duckdb_mb": 14.0,
        "est_parquet_mb": 9.0,
        "est_jsonl_mb": 12.0,
    },
    "standard": {
        "rows": 900_000,
        "chunk": 50_000,
        "target_range_mb": "500-1024 MB",
        "est_sqlite_mb": 395.0,
        "est_duckdb_mb": 115.0,
        "est_parquet_mb": 72.0,
        "est_jsonl_mb": 160.0,
    },
    "enterprise": {
        "rows": 3_050_000,
        "chunk": 50_000,
        "target_range_mb": "1024-2560 MB",
        "est_sqlite_mb": 1340.0,
        "est_duckdb_mb": 390.0,
        "est_parquet_mb": 240.0,
        "est_jsonl_mb": 420.0,
    },
}


def _file_stats(path: Path) -> dict[str, Any]:
    size = path.stat().st_size if path.exists() else 0
    return {
        "file": path.name,
        "bytes": size,
        "mb": round(size / (1024 * 1024), 2),
    }


def _sha256_head(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for _ in range(16):
            blk = fh.read(1024 * 1024)
            if not blk:
                break
            h.update(blk)
    return h.hexdigest()


def build_artifacts(profile: str, out_dir: Path, seed: int) -> dict[str, Any]:
    spec = PROFILES[profile]
    total_rows = int(spec["rows"])
    chunk_size = int(spec["chunk"])
    out_dir.mkdir(parents=True, exist_ok=True)

    sqlite_path = out_dir / "ledger.sqlite3"
    duckdb_path = out_dir / "warehouse.duckdb"
    upi_pq_path = out_dir / "upi_transactions.parquet"
    bank_pq_path = out_dir / "bank_settlements.parquet"
    jsonl_path = out_dir / "benchmark_events.jsonl"
    manifest_path = out_dir / "manifest.json"

    for p in (sqlite_path, duckdb_path, upi_pq_path, bank_pq_path, jsonl_path):
        if p.exists():
            p.unlink()

    t0 = time.perf_counter()
    rng = random.Random(seed)
    start_dt = datetime(2026, 1, 1, 8, 0, 0)
    base_rrn = 710000000000

    conn = sqlite3.connect(str(sqlite_path))
    conn.execute("PRAGMA journal_mode=OFF")
    conn.execute("PRAGMA synchronous=OFF")
    apply_migrations(conn)

    upi_schema = pa.schema(
        [
            ("tx_id", pa.string()),
            ("ref_id", pa.string()),
            ("tx_date", pa.string()),
            ("month", pa.string()),
            ("merchant", pa.string()),
            ("vpa", pa.string()),
            ("category", pa.string()),
            ("tx_type", pa.string()),
            ("status", pa.string()),
            ("amount", pa.float64()),
            ("institution", pa.string()),
            ("currency", pa.string()),
        ]
    )
    bank_schema = pa.schema(
        [
            ("bank_id", pa.string()),
            ("ref_id", pa.string()),
            ("tx_date", pa.string()),
            ("status", pa.string()),
            ("amount", pa.float64()),
            ("institution", pa.string()),
            ("narration", pa.string()),
            ("merchant_hint", pa.string()),
            ("currency", pa.string()),
        ]
    )

    upi_writer = pq.ParquetWriter(str(upi_pq_path), upi_schema, compression="zstd")
    bank_writer = pq.ParquetWriter(str(bank_pq_path), bank_schema, compression="zstd")

    anomaly_total = 0
    written = 0
    # Bound JSONL sample/event stream proportionally so smoke stays ~55-90 MB and enterprise stays <=2.5 GB
    jsonl_stride = 1 if profile == "smoke" else (2 if profile == "standard" else 3)

    with jsonl_path.open("w", encoding="utf-8") as jfh:
        while written < total_rows:
            batch_n = min(chunk_size, total_rows - written)
            upi_sql_rows: list[tuple[Any, ...]] = []
            bank_sql_rows: list[tuple[Any, ...]] = []
            u_cols: dict[str, list[Any]] = {k: [] for k in upi_schema.names}
            b_cols: dict[str, list[Any]] = {k: [] for k in bank_schema.names}
            f_sql_rows: list[tuple[Any, ...]] = []

            for offset in range(1, batch_n + 1):
                idx = written + offset
                merchant, vpa, category, (lo, hi) = MERCHANTS[idx % len(MERCHANTS)]
                upi_inst = UPI_APPS[idx % len(UPI_APPS)]
                bank_inst = BANKS[idx % len(BANKS)]
                day_off = (idx * 7) % 360
                min_off = (idx * 13) % 1440
                dt = start_dt + timedelta(days=day_off, minutes=min_off)
                dt_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                month_str = dt_str[:7]
                amt = round(rng.uniform(lo, hi), 2)
                ref = str(base_rrn + idx)
                tx_id = f"UPI-{idx:07d}"
                bank_id = f"BNK-{idx:07d}"
                bank_dt_str = (dt + timedelta(hours=rng.uniform(0.1, 36.0))).strftime("%Y-%m-%d %H:%M:%S")

                is_anom = (idx % 25) == 0
                if is_anom:
                    anomaly_total += 1
                    bank_status = "PENDING"
                    bank_amt = amt
                    code = "PENDING_VS_SETTLED"
                    sev = "CRITICAL"
                    risk = 88
                    detail = f"UPI COMPLETED vs Bank PENDING for ref {ref}"
                    f_sql_rows.append(
                        (f"FND-{anomaly_total:06d}", f"scale-{profile}", code, sev, "exact_utr", tx_id, ref, detail, risk, '["STATE_MISMATCH_SETTLEMENT"]', "Hold payout confirmation", 0.0, json.dumps([bank_id]))
                    )
                else:
                    bank_status = "SETTLED"
                    bank_amt = amt

                narration = f"UPI/DR/{ref}/{merchant.upper()}/{bank_inst.upper()}/PAY"

                upi_sql_rows.append((tx_id, ref, dt_str, month_str, merchant, vpa, category, "DEBIT", "COMPLETED", amt, upi_inst, "INR"))
                bank_sql_rows.append((bank_id, ref, bank_dt_str, bank_status, bank_amt, bank_inst, narration, merchant, "INR"))

                u_cols["tx_id"].append(tx_id)
                u_cols["ref_id"].append(ref)
                u_cols["tx_date"].append(dt_str)
                u_cols["month"].append(month_str)
                u_cols["merchant"].append(merchant)
                u_cols["vpa"].append(vpa)
                u_cols["category"].append(category)
                u_cols["tx_type"].append("DEBIT")
                u_cols["status"].append("COMPLETED")
                u_cols["amount"].append(amt)
                u_cols["institution"].append(upi_inst)
                u_cols["currency"].append("INR")

                b_cols["bank_id"].append(bank_id)
                b_cols["ref_id"].append(ref)
                b_cols["tx_date"].append(bank_dt_str)
                b_cols["status"].append(bank_status)
                b_cols["amount"].append(bank_amt)
                b_cols["institution"].append(bank_inst)
                b_cols["narration"].append(narration)
                b_cols["merchant_hint"].append(merchant)
                b_cols["currency"].append("INR")

                if idx % jsonl_stride == 0:
                    jfh.write(
                        f'{{"tx_id":"{tx_id}","ref_id":"{ref}","bank":"{bank_inst}","app":"{upi_inst}","cat":"{category}","amt":{amt:.2f},"status":"{bank_status}","ts":"{dt_str}"}}\n'
                    )

            conn.executemany(
                "INSERT INTO upi_tx VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                upi_sql_rows,
            )
            conn.executemany(
                "INSERT INTO bank_tx VALUES (?,?,?,?,?,?,?,?,?)",
                bank_sql_rows,
            )
            if f_sql_rows:
                conn.executemany(
                    "INSERT INTO findings (finding_id,batch_id,code,severity,stage,tx_id,ref_id,detail,risk_score,reason_codes,recommended_action,amount_delta,matched_ids) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    f_sql_rows,
                )
            conn.commit()
            upi_writer.write_table(pa.table(u_cols, schema=upi_schema))
            bank_writer.write_table(pa.table(b_cols, schema=bank_schema))
            written += batch_n

    upi_writer.close()
    bank_writer.close()
    conn.close()

    # Build DuckDB analytical warehouse directly from Parquet files
    dcon = duckdb.connect(str(duckdb_path))
    dcon.execute("CREATE TABLE upi_tx AS SELECT * FROM read_parquet(?)", [str(upi_pq_path)])
    dcon.execute("CREATE TABLE bank_tx AS SELECT * FROM read_parquet(?)", [str(bank_pq_path)])
    dcon.execute(
        """
        CREATE TABLE monthly_category_rollup AS
        SELECT month, category, institution, COUNT(*) AS tx_count, ROUND(SUM(amount), 2) AS total_inr
        FROM upi_tx GROUP BY month, category, institution ORDER BY month, total_inr DESC
        """
    )
    dcon.close()

    elapsed = time.perf_counter() - t0
    files = [
        _file_stats(sqlite_path),
        _file_stats(duckdb_path),
        _file_stats(upi_pq_path),
        _file_stats(bank_pq_path),
        _file_stats(jsonl_path),
    ]
    total_bytes = sum(int(f["bytes"]) for f in files)
    manifest: dict[str, Any] = {
        "profile": profile,
        "generated_at": datetime.now(UTC).isoformat(),
        "seed": seed,
        "paired_rows": total_rows,
        "total_ledger_rows": total_rows * 2,
        "anomalies_planted": anomaly_total,
        "elapsed_seconds": round(elapsed, 2),
        "write_rows_per_sec": round((total_rows * 2) / max(0.01, elapsed), 1),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "target_range_mb": spec["target_range_mb"],
        "files": files,
        "parquet_sha256_head": _sha256_head(upi_pq_path),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build deterministic scale datasets into gitignored artifacts/.")
    parser.add_argument("--profile", choices=tuple(PROFILES), default="smoke")
    parser.add_argument("--out-dir", default=str(ROOT / "artifacts"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--plan-only", action="store_true", help="Print sizing math without writing disk artifacts.")
    args = parser.parse_args()

    if args.plan_only:
        spec = PROFILES[args.profile]
        est_total = spec["est_sqlite_mb"] + spec["est_duckdb_mb"] + spec["est_parquet_mb"] + spec["est_jsonl_mb"]
        print(json.dumps({"profile": args.profile, **spec, "est_total_mb": round(est_total, 1)}, indent=2))
        return 0

    manifest = build_artifacts(args.profile, Path(args.out_dir), args.seed)
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
