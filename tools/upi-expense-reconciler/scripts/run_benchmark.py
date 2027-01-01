#!/usr/bin/env python3
"""Reproducible throughput & accuracy benchmark (rows/sec, Precision, Recall, F1, MCC)."""

from __future__ import annotations

import argparse
import json
import sys
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from upi_reconciler.engine.matcher import ReconciliationEngine, evaluate_against_ground_truth  # noqa: E402
from upi_reconciler.generator import generate_dataset  # noqa: E402
from upi_reconciler.schemas import ReconciliationConfigSchema  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark upi-expense-reconciler matching accuracy and speed.")
    parser.add_argument("--rows", type=int, default=25_000, help="Number of base transactions to synthesize.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--anomaly-rate", type=float, default=0.05)
    parser.add_argument("--out", help="Optional JSON output path.")
    args = parser.parse_args()

    ds = generate_dataset(num_transactions=args.rows, seed=args.seed, anomaly_rate=args.anomaly_rate)
    cfg = ReconciliationConfigSchema(enable_split_matching=False, enable_fuzzy_matching=False)
    tracemalloc.start()
    report = ReconciliationEngine(cfg).run(ds.upi_rows, ds.bank_rows, batch_label=f"bench-{args.rows}")
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    scores = evaluate_against_ground_truth(report, ds.ground_truth)
    result = {
        "seed": args.seed,
        "upi_rows": len(ds.upi_rows),
        "bank_rows": len(ds.bank_rows),
        "total_rows": len(ds.upi_rows) + len(ds.bank_rows),
        "processing_ms": report.summary["processing_ms"],
        "rows_per_sec": report.summary["rows_per_sec"],
        "peak_memory_mb": round(peak_bytes / (1024 * 1024), 2),
        "match_rate": report.summary["match_rate"],
        "findings_count": report.summary["findings_count"],
        "anomaly_counts": report.anomaly_counts,
        "evaluation": scores,
    }
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
