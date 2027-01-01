#!/usr/bin/env python3
"""
upi-expense-reconciler — Zero-dependency Python + SQLite UPI & Bank Settlement Reconciler.

Detects:
  - Duplicate debits (same merchant/amount within configurable window)
  - Reversed / failed refund pairs
  - Pending-vs-settled mismatches against a bank settlement CSV
  - Amount rounding / fee discrepancies
  - Monthly & category rollups exported to JSON, CSV, or Markdown

Usage:
  python3 reconciler.py --upi data/sample_upi.csv --bank data/sample_bank.csv --format md
  python3 reconciler.py --upi data/sample_upi.csv --bank data/sample_bank.csv --db ledger.sqlite --out report.json --format json
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def _parse_amount(raw: str) -> float:
    return round(float(str(raw).replace(",", "").replace("₹", "").strip()), 2)


def _parse_date(raw: str) -> datetime:
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw.strip(), fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported date format: {raw!r}")


def load_csv_rows(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return [{k.strip(): (v.strip() if v is not None else "") for k, v in row.items()} for row in csv.DictReader(fh)]


def reconcile_records(
    upi_rows: List[Dict[str, str]],
    bank_rows: List[Dict[str, str]],
    duplicate_window_minutes: int = 30,
    rounding_tolerance: float = 0.05,
) -> Dict[str, object]:
    bank_by_ref: Dict[str, Dict[str, str]] = {}
    for b in bank_rows:
        ref = b.get("ref_id", "").strip()
        if ref:
            bank_by_ref[ref] = b

    findings: List[Dict[str, object]] = []
    seen_recent: List[Tuple[str, float, datetime, str]] = []
    monthly_totals: Dict[str, float] = defaultdict(float)
    category_totals: Dict[str, float] = defaultdict(float)
    matched_count = 0
    total_spend = 0.0
    total_refunds = 0.0
    seen_bank_refs = set()

    for row in upi_rows:
        tx_id = row.get("tx_id", "")
        ref = row.get("ref_id", "")
        dt = _parse_date(row.get("date", "1970-01-01"))
        merchant = row.get("merchant", "Unknown")
        category = row.get("category", "Uncategorized") or "Uncategorized"
        tx_type = row.get("type", "DEBIT").upper()
        status = row.get("status", "COMPLETED").upper()
        amt = _parse_amount(row.get("amount", "0"))
        month_key = dt.strftime("%Y-%m")

        # Track net monthly spend (ignore FAILED/REVERSED when computing net settled)
        if status in ("COMPLETED", "SETTLED", "SUCCESS"):
            if tx_type == "REFUND":
                total_refunds = round(total_refunds + amt, 2)
                monthly_totals[month_key] = round(monthly_totals[month_key] - amt, 2)
                category_totals[category] = round(category_totals[category] - amt, 2)
            else:
                total_spend = round(total_spend + amt, 2)
                monthly_totals[month_key] = round(monthly_totals[month_key] + amt, 2)
                category_totals[category] = round(category_totals[category] + amt, 2)

        # 1. Duplicate debit check
        if tx_type == "DEBIT" and status not in ("FAILED", "REVERSED"):
            for prev_m, prev_a, prev_dt, prev_id in seen_recent:
                delta_min = abs((dt - prev_dt).total_seconds()) / 60.0
                if prev_m.lower() == merchant.lower() and abs(prev_a - amt) < 0.005 and delta_min <= duplicate_window_minutes:
                    findings.append({
                        "code": "DUPLICATE_DEBIT",
                        "severity": "HIGH",
                        "tx_id": tx_id,
                        "ref_id": ref,
                        "detail": f"Matches {prev_id} ({merchant}, ₹{amt:.2f}) within {delta_min:.0f} min window.",
                    })
                    break
            seen_recent.append((merchant, amt, dt, tx_id))

        # 2. Bank settlement cross-check
        bank = bank_by_ref.get(ref) if ref else None
        if bank:
            seen_bank_refs.add(ref)
            b_status = bank.get("status", "").upper()
            b_amt = _parse_amount(bank.get("amount", "0"))
            diff = round(abs(amt - b_amt), 2)
            if status in ("COMPLETED", "SETTLED", "SUCCESS") and b_status in ("PENDING", "PROCESSING", "HOLD"):
                findings.append({
                    "code": "PENDING_VS_SETTLED",
                    "severity": "CRITICAL",
                    "tx_id": tx_id,
                    "ref_id": ref,
                    "detail": f"App reports {status}, but bank settlement is still {b_status}. Do not mark as completed.",
                })
            elif status == "REVERSED" and b_status in ("SETTLED", "COMPLETED"):
                findings.append({
                    "code": "REVERSAL_STILL_DEBITED",
                    "severity": "HIGH",
                    "tx_id": tx_id,
                    "ref_id": ref,
                    "detail": f"App shows REVERSED, but bank settlement remains {b_status} (₹{b_amt:.2f}).",
                })
            elif diff > rounding_tolerance:
                findings.append({
                    "code": "AMOUNT_MISMATCH",
                    "severity": "MEDIUM",
                    "tx_id": tx_id,
                    "ref_id": ref,
                    "detail": f"UPI ₹{amt:.2f} vs Bank ₹{b_amt:.2f} (delta ₹{diff:.2f} > tolerance ₹{rounding_tolerance:.2f}).",
                })
            elif diff > 0:
                findings.append({
                    "code": "ROUNDING_DIFF",
                    "severity": "LOW",
                    "tx_id": tx_id,
                    "ref_id": ref,
                    "detail": f"Sub-tolerance rounding delta of ₹{diff:.2f} (UPI ₹{amt:.2f} vs Bank ₹{b_amt:.2f}).",
                })
            else:
                matched_count += 1
        elif ref and status in ("COMPLETED", "SETTLED", "SUCCESS"):
            findings.append({
                "code": "MISSING_IN_BANK",
                "severity": "HIGH",
                "tx_id": tx_id,
                "ref_id": ref,
                "detail": f"No matching settlement entry for ref_id {ref} (₹{amt:.2f}, {merchant}).",
            })

    # 3. Orphan entries only in bank CSV
    for ref, b in bank_by_ref.items():
        if ref not in seen_bank_refs:
            findings.append({
                "code": "ORPHAN_BANK_ENTRY",
                "severity": "MEDIUM",
                "tx_id": b.get("bank_id", ""),
                "ref_id": ref,
                "detail": f"Bank lists ref_id {ref} (₹{_parse_amount(b.get('amount', '0')):.2f}) absent from UPI ledger.",
            })

    return {
        "summary": {
            "upi_rows": len(upi_rows),
            "bank_rows": len(bank_rows),
            "clean_matches": matched_count,
            "findings_count": len(findings),
            "gross_spend": total_spend,
            "total_refunds": total_refunds,
            "net_spend": round(total_spend - total_refunds, 2),
        },
        "monthly_totals": dict(sorted(monthly_totals.items())),
        "category_totals": dict(sorted(category_totals.items(), key=lambda kv: kv[1], reverse=True)),
        "findings": findings,
    }


def persist_sqlite(db_path: Path, upi_rows: List[Dict[str, str]], bank_rows: List[Dict[str, str]], report: Dict[str, object]) -> None:
    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS upi_tx (tx_id TEXT PRIMARY KEY, ref_id TEXT, tx_date TEXT, merchant TEXT, category TEXT, tx_type TEXT, status TEXT, amount REAL);
            CREATE TABLE IF NOT EXISTS bank_tx (bank_id TEXT PRIMARY KEY, ref_id TEXT, tx_date TEXT, status TEXT, amount REAL);
            CREATE TABLE IF NOT EXISTS findings (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT, severity TEXT, tx_id TEXT, ref_id TEXT, detail TEXT);
            DELETE FROM upi_tx; DELETE FROM bank_tx; DELETE FROM findings;
        """)
        for r in upi_rows:
            conn.execute(
                "INSERT OR REPLACE INTO upi_tx VALUES (?,?,?,?,?,?,?,?)",
                (r.get("tx_id"), r.get("ref_id"), r.get("date"), r.get("merchant"), r.get("category"), r.get("type"), r.get("status"), _parse_amount(r.get("amount", "0"))),
            )
        for b in bank_rows:
            conn.execute(
                "INSERT OR REPLACE INTO bank_tx VALUES (?,?,?,?,?)",
                (b.get("bank_id"), b.get("ref_id"), b.get("date"), b.get("status"), _parse_amount(b.get("amount", "0"))),
            )
        for f in report["findings"]:
            conn.execute(
                "INSERT INTO findings(code, severity, tx_id, ref_id, detail) VALUES (?,?,?,?,?)",
                (f["code"], f["severity"], f["tx_id"], f["ref_id"], f["detail"]),
            )
        conn.commit()
    finally:
        conn.close()


def format_markdown(report: Dict[str, object]) -> str:
    s = report["summary"]
    lines = [
        "# UPI & Bank Settlement Reconciliation Report",
        "",
        f"- **UPI Rows:** {s['upi_rows']} | **Bank Rows:** {s['bank_rows']} | **Clean Matches:** {s['clean_matches']}",
        f"- **Gross Spend:** ₹{s['gross_spend']:.2f} | **Refunds:** ₹{s['total_refunds']:.2f} | **Net Spend:** ₹{s['net_spend']:.2f}",
        f"- **Total Findings Flagged:** {s['findings_count']}",
        "",
        "## Flagged Mismatches & Exceptions",
        "",
        "| Severity | Code | Tx ID | Ref ID | Detail |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for f in report["findings"]:
        lines.append(f"| `{f['severity']}` | `{f['code']}` | `{f['tx_id']}` | `{f['ref_id']}` | {f['detail']} |")
    lines.extend(["", "## Monthly Net Totals", "", "| Month | Net (₹) |", "| :--- | ---: |"])
    for m, v in report["monthly_totals"].items():
        lines.append(f"| {m} | {v:.2f} |")
    return "\n".join(lines) + "\n"


def format_csv(report: Dict[str, object]) -> str:
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["severity", "code", "tx_id", "ref_id", "detail"])
    w.writeheader()
    for f in report["findings"]:
        w.writerow(f)
    return buf.getvalue()


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Reconcile UPI expense CSV exports against bank settlement records.")
    ap.add_argument("--upi", required=True, type=Path, help="Path to UPI ledger CSV")
    ap.add_argument("--bank", required=True, type=Path, help="Path to bank settlement CSV")
    ap.add_argument("--window", type=int, default=30, help="Duplicate debit window in minutes (default: 30)")
    ap.add_argument("--tolerance", type=float, default=0.05, help="Rounding tolerance (default: 0.05)")
    ap.add_argument("--db", type=Path, help="Optional SQLite output database path")
    ap.add_argument("--format", choices=("json", "md", "csv"), default="md", help="Output report format")
    ap.add_argument("--out", type=Path, help="Optional output file path (defaults to stdout)")
    args = ap.parse_args(argv)

    upi_rows = load_csv_rows(args.upi)
    bank_rows = load_csv_rows(args.bank)
    report = reconcile_records(upi_rows, bank_rows, args.window, args.tolerance)
    if args.db:
        persist_sqlite(args.db, upi_rows, bank_rows, report)

    if args.format == "json":
        text = json.dumps(report, indent=2, ensure_ascii=False)
    elif args.format == "csv":
        text = format_csv(report)
    else:
        text = format_markdown(report)

    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
