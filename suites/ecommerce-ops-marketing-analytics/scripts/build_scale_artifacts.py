#!/usr/bin/env python3
"""Deterministic multi-tier scale artifact builder (JSONL + Snappy Parquet + DuckDB)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

PROFILES: dict[str, dict[str, Any]] = {
    "smoke": {
        "rows": 210_000,
        "jsonl_bpr": 268,
        "parquet_bpr": 22,
        "duckdb_bpr": 24,
        "description": "End-to-end verification (~62-66 MB across JSONL + Parquet + DuckDB).",
    },
    "standard": {
        "rows": 3_000_000,
        "jsonl_bpr": 268,
        "parquet_bpr": 22,
        "duckdb_bpr": 24,
        "description": "Standard 3.0M e-commerce orders & touchpoints warehouse (~895-910 MB).",
    },
    "enterprise": {
        "rows": 6_000_000,
        "jsonl_bpr": 268,
        "parquet_bpr": 22,
        "duckdb_bpr": 24,
        "description": "Enterprise 6.0M Indian e-commerce orders, tickets, refunds & touchpoints (~1.79-1.82 GB).",
    },
}

_CHANNELS = ("upi", "meta_ads", "google_search", "email", "whatsapp_crm", "organic")
_COHORTS = ("2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12")
_INTENTS = ("DELIVERY_DELAY", "WRONG_OR_DAMAGED_ITEM", "REFUND_PENDING", "FRAUD_OR_CHARGEBACK", "WARRANTY_CLAIM", "ACCOUNT_OR_PAYMENT")


def _plan(profile: str) -> dict[str, Any]:
    cfg = PROFILES[profile]
    rows = int(cfg["rows"])
    j_mb = (rows * int(cfg["jsonl_bpr"])) / (1024 * 1024)
    p_mb = (rows * int(cfg["parquet_bpr"])) / (1024 * 1024)
    d_mb = (rows * int(cfg["duckdb_bpr"])) / (1024 * 1024)
    return {
        "profile": profile,
        "description": cfg["description"],
        "rows": rows,
        "estimated_jsonl_mb": round(j_mb, 2),
        "estimated_parquet_mb": round(p_mb, 2),
        "estimated_duckdb_mb": round(d_mb, 2),
        "estimated_total_mb": round(j_mb + p_mb + d_mb, 2),
        "output_dir": str(ROOT / "artifacts" / profile),
    }


def _generate(profile: str) -> None:
    import duckdb
    import pyarrow as pa
    import pyarrow.parquet as pq

    cfg = PROFILES[profile]
    rows = int(cfg["rows"])
    out_dir = ROOT / "artifacts" / profile
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "orders_events.jsonl"
    parquet_path = out_dir / "orders_events.parquet"
    duckdb_path = out_dir / "warehouse.duckdb"
    if duckdb_path.exists():
        duckdb_path.unlink()

    cols: dict[str, list[Any]] = {
        "order_id": [], "customer_id": [], "cohort_month": [], "order_month": [],
        "channel": [], "gross_revenue_inr": [], "cogs_inr": [], "shipping_inr": [],
        "marketing_spend_inr": [], "ticket_intent": [], "refunded": [],
    }
    writer: pq.ParquetWriter | None = None
    chunk = 35_000

    with jsonl_path.open("w", encoding="utf-8") as fh:
        for i in range(rows):
            oid = f"ORD-{i + 1:07d}"
            cid = f"CUST-{(i % 250_000) + 1:06d}"
            cm = _COHORTS[i % 6]
            om = _COHORTS[min(5, (i % 6) + (i & 1))]
            ch = _CHANNELS[i % 6]
            gross = round(499.0 + ((i * 37) % 9500), 2)
            cogs = round(gross * 0.48, 2)
            ship = round(55.0 + (i % 80), 2)
            mkt = round(gross * 0.11, 2)
            intent = _INTENTS[i % 6]
            ref = 1 if (i % 13 == 0) else 0

            fh.write(
                f'{{"order_id":"{oid}","customer_id":"{cid}","cohort_month":"{cm}","order_month":"{om}",'
                f'"channel":"{ch}","gross_revenue_inr":{gross},"cogs_inr":{cogs},"shipping_inr":{ship},'
                f'"marketing_spend_inr":{mkt},"ticket_intent":"{intent}","refunded":{ref}}}\n'
            )
            cols["order_id"].append(oid)
            cols["customer_id"].append(cid)
            cols["cohort_month"].append(cm)
            cols["order_month"].append(om)
            cols["channel"].append(ch)
            cols["gross_revenue_inr"].append(gross)
            cols["cogs_inr"].append(cogs)
            cols["shipping_inr"].append(ship)
            cols["marketing_spend_inr"].append(mkt)
            cols["ticket_intent"].append(intent)
            cols["refunded"].append(ref)

            if len(cols["order_id"]) >= chunk:
                tbl = pa.table(cols)
                if writer is None:
                    writer = pq.ParquetWriter(str(parquet_path), tbl.schema, compression="snappy")
                writer.write_table(tbl)
                for lst in cols.values():
                    lst.clear()

        if cols["order_id"]:
            tbl = pa.table(cols)
            if writer is None:
                writer = pq.ParquetWriter(str(parquet_path), tbl.schema, compression="snappy")
            writer.write_table(tbl)

    if writer is not None:
        writer.close()

    dcon = duckdb.connect(str(duckdb_path))
    dcon.execute(f"CREATE TABLE orders_events AS SELECT * FROM read_parquet('{parquet_path}')")
    dcon.close()

    j_mb = jsonl_path.stat().st_size / (1024 * 1024)
    p_mb = parquet_path.stat().st_size / (1024 * 1024)
    d_mb = duckdb_path.stat().st_size / (1024 * 1024)
    manifest = {
        "profile": profile,
        "rows": rows,
        "jsonl_mb": round(j_mb, 2),
        "parquet_mb": round(p_mb, 2),
        "duckdb_mb": round(d_mb, 2),
        "total_mb": round(j_mb + p_mb + d_mb, 2),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Suite 2 scale datasets inside artifacts/.")
    ap.add_argument("--profile", choices=tuple(PROFILES.keys()), default="smoke")
    ap.add_argument("--plan-only", action="store_true")
    args = ap.parse_args()
    if args.plan_only:
        print(json.dumps(_plan(args.profile), indent=2))
        return 0
    _generate(args.profile)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
