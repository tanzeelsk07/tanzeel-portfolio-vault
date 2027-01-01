"""Multi-format reconciliation report exporters (JSON, CSV, Markdown, HTML, Audit Bundle)."""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any

from .exceptions import ExportFormatError
from .models import ReconciliationReport


def to_json(report: ReconciliationReport) -> str:
    return json.dumps(report.to_dict(), indent=2, ensure_ascii=False)


def to_csv(report: ReconciliationReport) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "finding_id",
            "severity",
            "risk_score",
            "stage",
            "code",
            "tx_id",
            "ref_id",
            "amount_delta",
            "reason_codes",
            "recommended_action",
            "detail",
        ]
    )
    for f in report.findings:
        writer.writerow(
            [
                f.finding_id,
                f.severity,
                f.risk_score,
                f.stage,
                f.code,
                f.tx_id,
                f.ref_id,
                f"{f.amount_delta:.2f}",
                "|".join(f.reason_codes),
                f.recommended_action,
                f.detail,
            ]
        )
    return buf.getvalue()


def to_markdown(report: ReconciliationReport) -> str:
    s = report.summary
    lines = [
        "# UPI & Bank Settlement Reconciliation Report",
        "",
        f"- **Batch ID:** `{report.batch_id or 'ephemeral'}`",
        f"- **UPI Rows:** {s['upi_rows']} | **Bank Rows:** {s['bank_rows']}",
        f"- **Exact Matches:** {s['clean_matches']} | **Fuzzy Matches:** {s.get('fuzzy_matches', 0)} | **Split Matches:** {s.get('split_matches', 0)} | **Findings:** {s['findings_count']}",
        f"- **Match Rate:** {float(str(s.get('match_rate', 0.0))) * 100:.1f}%",
        f"- **Gross Spend:** ₹{float(str(s['gross_spend'])):,.2f} | **Refunds:** ₹{float(str(s['total_refunds'])):,.2f} | **Net Spend:** ₹{float(str(s['net_spend'])):,.2f}",
        "",
        "## Findings",
        "| Risk | Severity | Stage | Code | TX ID | Ref ID | Detail |",
        "| ---: | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for f in sorted(report.findings, key=lambda x: x.risk_score, reverse=True):
        lines.append(
            f"| {f.risk_score} | `{f.severity}` | `{f.stage}` | `{f.code}` | `{f.tx_id}` | `{f.ref_id}` | {f.detail} |"
        )
    lines.extend(["", "## Monthly Net Totals", "| Month | Net (INR) |", "| :--- | ---: |"])
    for month, val in report.monthly_totals.items():
        lines.append(f"| {month} | ₹{val:,.2f} |")
    lines.extend(["", "## Category Totals", "| Category | Net (INR) |", "| :--- | ---: |"])
    for cat, val in report.category_totals.items():
        lines.append(f"| {cat} | ₹{val:,.2f} |")
    return "\n".join(lines) + "\n"


def to_html(report: ReconciliationReport) -> str:
    s = report.summary
    rows_html = "".join(
        f"<tr>"
        f"<td>{f.risk_score}</td>"
        f"<td><strong>{html.escape(f.severity)}</strong></td>"
        f"<td><code>{html.escape(f.stage)}</code></td>"
        f"<td><code>{html.escape(f.code)}</code></td>"
        f"<td><code>{html.escape(f.tx_id)}</code></td>"
        f"<td><code>{html.escape(f.ref_id)}</code></td>"
        f"<td>{html.escape(f.detail)}</td>"
        f"</tr>"
        for f in sorted(report.findings, key=lambda x: x.risk_score, reverse=True)
    )
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>UPI Reconciliation Report</title>"
        "<style>"
        "body{font-family:Inter,system-ui,sans-serif;background:#0b1017;color:#f3f6fa;margin:0;padding:28px;line-height:1.5}"
        "h1{margin:0 0 8px;color:#e8b86d;font-size:1.5rem}"
        ".meta{color:#a8b2c2;font-size:.9rem;margin-bottom:18px}"
        "table{width:100%;border-collapse:collapse;font-size:.86rem}"
        "th,td{padding:9px 10px;border-bottom:1px solid #223041;text-align:left}"
        "th{color:#5ce1e6;font-weight:600}"
        "code{font-family:'JetBrains Mono',monospace;font-size:.82rem}"
        "</style></head><body>"
        "<h1>UPI Reconciliation Report</h1>"
        f"<p class='meta'>Batch: <code>{html.escape(report.batch_id or 'ephemeral')}</code> &middot; "
        f"Rows: {s['upi_rows']} UPI / {s['bank_rows']} Bank &middot; "
        f"Exact Matches: {s['clean_matches']} &middot; Findings: {s['findings_count']} &middot; "
        f"Net Spend: &#8377;{float(str(s['net_spend'])):,.2f}</p>"
        "<table><thead><tr><th>Risk</th><th>Severity</th><th>Stage</th><th>Code</th>"
        "<th>TX ID</th><th>Ref ID</th><th>Detail</th></tr></thead>"
        f"<tbody>{rows_html}</tbody></table></body></html>"
    )


def export_report(report: ReconciliationReport, fmt: str) -> tuple[str, str]:
    """Return ``(payload, media_type)`` for the requested export format."""
    norm = fmt.strip().lower()
    if norm == "json":
        return to_json(report), "application/json"
    if norm == "csv":
        return to_csv(report), "text/csv"
    if norm in {"md", "markdown"}:
        return to_markdown(report), "text/markdown"
    if norm == "html":
        return to_html(report), "text/html"
    raise ExportFormatError(f"Unsupported export format {fmt!r}. Use json, csv, md, or html.")


def batch_dict_to_report(payload: dict[str, Any]) -> ReconciliationReport:
    """Rehydrate a lightweight ReconciliationReport from stored SQLite batch dict."""
    from .models import Finding, MatchLink

    findings = [
        Finding(
            finding_id=str(f.get("finding_id", "")),
            code=str(f["code"]),
            severity=str(f["severity"]),
            stage=str(f.get("stage", "reconcile")),
            tx_id=str(f["tx_id"]),
            ref_id=str(f["ref_id"]),
            detail=str(f["detail"]),
            risk_score=int(f.get("risk_score", 0)),
            reason_codes=tuple(f.get("reason_codes", ())),
            recommended_action=str(f.get("recommended_action", "")),
            amount_delta=float(f.get("amount_delta", 0.0)),
            matched_ids=tuple(f.get("matched_ids", ())),
        )
        for f in payload.get("findings", [])
    ]
    match_links = [
        MatchLink(
            match_type=str(m["match_type"]),
            confidence=float(m["confidence"]),
            upi_tx_ids=tuple(m["upi_tx_ids"]),
            bank_ids=tuple(m["bank_ids"]),
            ref_ids=tuple(m["ref_ids"]),
            amount_upi=float(m["amount_upi"]),
            amount_bank=float(m["amount_bank"]),
            settlement_lag_hours=float(m["settlement_lag_hours"]) if m.get("settlement_lag_hours") is not None else None,
            note=str(m.get("note", "")),
        )
        for m in payload.get("match_links", [])
    ]
    return ReconciliationReport(
        batch_id=str(payload.get("batch_id", "")),
        batch_label=str(payload.get("batch_label", "")),
        summary=dict(payload.get("summary", {})),
        monthly_totals=dict(payload.get("monthly_totals", {})),
        category_totals=dict(payload.get("category_totals", {})),
        anomaly_counts=dict(payload.get("anomaly_counts", {})),
        findings=findings,
        match_links=match_links,
        stage_counts=dict(payload.get("stage_counts", {})),
    )


__all__ = ["batch_dict_to_report", "export_report", "to_csv", "to_html", "to_json", "to_markdown"]
