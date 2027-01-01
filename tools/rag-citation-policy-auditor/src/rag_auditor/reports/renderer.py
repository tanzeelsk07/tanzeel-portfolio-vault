"""Markdown and escaped self-contained HTML compliance report renderers."""

from __future__ import annotations

import html
from typing import Any


def render_markdown(report: dict[str, Any]) -> str:
    """Render either a v3 AuditResponse dict or legacy audit_answer dict as Markdown."""
    s = report["summary"]
    lines = [
        "# RAG Citation & Policy Audit Report",
        "",
        (
            f"- **Total Claims:** {s['total_claims']} | **Supported:** {s['supported']} | "
            f"**Flagged:** {s['flagged']} | **Groundedness:** {s['grounded_pct']}%"
        ),
    ]
    if "compliance_status" in s:
        lines.append(
            f"- **Compliance Status:** `{s['compliance_status']}` | "
            f"**Blocks:** {s.get('policy_blocks', 0)} | **Warnings:** {s.get('policy_warnings', 0)}"
        )
    lines.extend([
        "",
        "| # | Verdict | Score | Claim | Reason |",
        "| -: | :--- | -: | :--- | :--- |",
    ])
    for c in report["claims"]:
        score_val = float(c.get("overlap", c.get("lexical_overlap", 0.0)))
        lines.append(f"| {c['index']} | `{c['verdict']}` | {score_val * 100:.0f}% | {c['claim']} | {c['reason']} |")
    viols = report.get("policy_violations", [])
    if viols:
        lines.extend(["", "## Policy Violations", ""])
        for v in viols:
            lines.append(f"- **[{v['severity']}]** `{v['rule_id']}` ({v['pack_id']}): {v['title']} — `{v['matched_text']}`")
    return "\n".join(lines) + "\n"


def render_html(report: dict[str, Any]) -> str:
    """Render a standalone HTML compliance report with strict HTML escaping."""
    s = report["summary"]
    audit_id = html.escape(str(report.get("audit_id", "local-audit")))
    lang = html.escape(str(report.get("language", "en")))
    status = html.escape(str(s.get("compliance_status", "PASS" if s["flagged"] == 0 else "WARN")))
    rows = []
    for c in report["claims"]:
        verdict = html.escape(str(c["verdict"]))
        score_val = float(c.get("lexical_overlap", c.get("overlap", 0.0)))
        claim = html.escape(str(c["claim"]))
        reason = html.escape(str(c["reason"]))
        rows.append(
            f"<tr><td>{c['index']}</td><td><code>{verdict}</code></td>"
            f"<td>{score_val * 100:.0f}%</td><td>{claim}</td><td>{reason}</td></tr>"
        )
    viol_items = []
    for v in report.get("policy_violations", []):
        viol_items.append(
            f"<li><strong>[{html.escape(str(v['severity']))}]</strong> "
            f"<code>{html.escape(str(v['rule_id']))}</code> — {html.escape(str(v['title']))}: "
            f"{html.escape(str(v['message']))}</li>"
        )
    viol_html = f"<ul>{''.join(viol_items)}</ul>" if viol_items else "<p>No policy violations detected.</p>"
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>Compliance Audit Report — {audit_id}</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:#0f172a;}"
        "table{width:100%;border-collapse:collapse;margin-top:14px;}th,td{border:1px solid #cbd5e1;padding:8px;text-align:left;vertical-align:top;}"
        "th{background:#f1f5f9;}code{background:#e2e8f0;padding:2px 5px;border-radius:4px;font-size:12px;}</style></head><body>"
        f"<h1>RAG Citation &amp; Policy Compliance Report</h1>"
        f"<p><strong>Audit ID:</strong> <code>{audit_id}</code> &middot; "
        f"<strong>Language:</strong> <code>{lang}</code> &middot; "
        f"<strong>Status:</strong> <code>{status}</code> &middot; "
        f"<strong>Groundedness:</strong> {s['grounded_pct']}% ({s['supported']}/{s['total_claims']})</p>"
        f"<table><thead><tr><th>#</th><th>Verdict</th><th>Overlap</th><th>Claim</th><th>Reason</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
        f"<h2>Policy Violations</h2>{viol_html}</body></html>"
    )
