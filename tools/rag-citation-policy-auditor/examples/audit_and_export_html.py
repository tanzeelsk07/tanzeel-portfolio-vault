#!/usr/bin/env python3
"""Runnable example: audit multilingual refund clauses and export an HTML compliance report."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rag_auditor.pipeline import default_policy_engine, run_audit  # noqa: E402
from rag_auditor.reports import render_html  # noqa: E402
from rag_auditor.schemas import AuditRequest  # noqa: E402


def main() -> int:
    engine = default_policy_engine(ROOT / "policies")
    req = AuditRequest(
        source_text="खंड 4.2: रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है।",
        answer_text="रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है। अंतिम चरण में अतिरिक्त शुल्क जुड़ेगा।",
        policy_packs=["enterprise_ai_grounding", "indian_consumer_rights"],
        persist=False,
    )
    res = run_audit(req, policy_engine=engine, record_metrics=False)
    html_out = render_html(res.model_dump())
    print(f"audit_id={res.audit_id} lang={res.language.value} status={res.summary.compliance_status} html_bytes={len(html_out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
