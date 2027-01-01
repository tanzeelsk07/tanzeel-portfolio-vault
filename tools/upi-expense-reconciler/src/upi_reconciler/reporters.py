from __future__ import annotations
import csv
import html
import io
import json
from .models import ReconciliationReport


def to_json(report: ReconciliationReport) -> str:
    return json.dumps(report.to_dict(), indent=2, ensure_ascii=False)


def to_markdown(report: ReconciliationReport) -> str:
    s = report.summary
    lines = [
        "# UPI & Bank Settlement Reconciliation Report",
        "",
        f"- **UPI Rows:** {s['upi_rows']} | **Bank Rows:** {s['bank_rows']} | **Clean Matches:** {s['clean_matches']}",
        f"- **Gross Spend:** ₹{s['gross_spend']:.2f} | **Refunds:** ₹{s['total_refunds']:.2f} | **Net Spend:** ₹{s['net_spend']:.2f}",
        f"- **Total Anomalies:** {s['findings_count']}",
        "",
        "## Flagged Findings",
        "",
        "| Severity | Code | Tx ID | Ref ID | Detail |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for f in report.findings:
        lines.append(f"| `{f.severity}` | `{f.code}` | `{f.tx_id}` | `{f.ref_id}` | {f.detail} |")
    lines.extend(["", "## Monthly Net Totals", "", "| Month | Net (₹) |", "| :--- | ---: |"])
    for m, v in report.monthly_totals.items():
        lines.append(f"| {m} | {v:.2f} |")
    return "\n".join(lines) + "\n"


def to_csv(report: ReconciliationReport) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["code", "severity", "tx_id", "ref_id", "detail"])
    w.writeheader()
    for f in report.findings:
        w.writerow(f.to_dict())
    return buf.getvalue()


def to_html(report: ReconciliationReport) -> str:
    s = report.summary
    rows = "".join(
        f"<tr><td>{html.escape(f.severity)}</td><td><code>{html.escape(f.code)}</code></td><td>{html.escape(f.tx_id)}</td><td>{html.escape(f.ref_id)}</td><td>{html.escape(f.detail)}</td></tr>"
        for f in report.findings
    )
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>UPI Reconciliation Report</title></head><body style='font-family:system-ui;background:#0c131d;color:#f6f1e7;padding:24px'><h1>UPI Reconciliation Report</h1><p>Clean: {s['clean_matches']} | Findings: {s['findings_count']} | Net: ₹{s['net_spend']:.2f}</p><table border='1' cellpadding='8' cellspacing='0' style='border-collapse:collapse;width:100%'><tr><th>Severity</th><th>Code</th><th>Tx ID</th><th>Ref ID</th><th>Detail</th></tr>{rows}</table></body></html>"
