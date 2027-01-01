from __future__ import annotations
import argparse
from pathlib import Path
from typing import List, Optional
from .parser import load_bank_csv, load_upi_csv
from .reporters import to_csv, to_html, to_json, to_markdown
from .rules import reconcile
from .store import save_to_sqlite


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="upi-reconcile", description="Reconcile UPI expense CSV exports against bank settlements.")
    ap.add_argument("--upi", required=True, type=Path)
    ap.add_argument("--bank", required=True, type=Path)
    ap.add_argument("--window", type=int, default=30)
    ap.add_argument("--tolerance", type=float, default=0.05)
    ap.add_argument("--high-value", type=float, default=10000.0)
    ap.add_argument("--db", type=Path)
    ap.add_argument("--format", choices=("json", "md", "csv", "html"), default="md")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--fail-on-critical", action="store_true")
    args = ap.parse_args(argv)

    upi_rows = load_upi_csv(args.upi)
    bank_rows = load_bank_csv(args.bank)
    report = reconcile(upi_rows, bank_rows, args.window, args.tolerance, args.high_value)
    if args.db:
        save_to_sqlite(args.db, upi_rows, bank_rows, report)

    out_text = {"json": to_json, "md": to_markdown, "csv": to_csv, "html": to_html}[args.format](report)
    if args.out:
        args.out.write_text(out_text, encoding="utf-8")
    else:
        print(out_text, end="")

    if args.fail_on_critical and any(f.severity == "CRITICAL" for f in report.findings):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
