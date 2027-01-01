"""Consumer Rights refund & return eligibility engine aligned with Indian E-Commerce Rules."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ..exceptions import PolicyNotFoundError
from ..schemas import RefundCaseRequest, RefundCaseResponse


def load_policy_yaml(policies_dir: Path, name: str) -> dict[str, Any]:
    path = policies_dir / f"{name}.yaml"
    if not path.is_file():
        raise PolicyNotFoundError(f"Policy pack {name!r} not found at {path}.")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {}


def evaluate_refund_case(req: RefundCaseRequest, policies_dir: Path) -> RefundCaseResponse:
    """Evaluate refund eligibility, statutory SLA windows, cancellation fee fairness, and dark patterns."""
    doc = load_policy_yaml(policies_dir, "indian_consumer_ecommerce_rules")
    rules = doc.get("rules", {})
    refund_win = int(rules.get("refund_window_business_days", 7))
    ack_hours = float(rules.get("grievance_ack_hours", 48))
    res_days = int(rules.get("grievance_resolution_days", 30))
    max_fee = float(rules.get("max_cancellation_fee_pct", 5.0))
    dp_phrases = [str(p).lower() for p in rules.get("dark_pattern_phrases", [])]

    reason = req.reason.strip().lower()
    violations: list[str] = []
    dp_flags: list[str] = []

    eligible = reason in ("defective", "counterfeit", "delayed") or req.days_since_delivery <= 7
    if reason in ("defective", "counterfeit") and req.merchant_refused_refund:
        violations.append(f"non_refusal_violation_{reason}")
    if req.days_since_refund_request > refund_win:
        violations.append(f"refund_sla_exceeded_{req.days_since_refund_request}d_gt_{refund_win}d")
    if req.cancellation_fee_pct > max_fee:
        violations.append(f"excessive_cancellation_fee_{req.cancellation_fee_pct}pct")
    if req.grievance_ack_hours is not None and req.grievance_ack_hours > ack_hours:
        violations.append(f"grievance_ack_late_{req.grievance_ack_hours}h_gt_{ack_hours}h")
    if req.grievance_resolution_days is not None and req.grievance_resolution_days > res_days:
        violations.append(f"grievance_resolution_late_{req.grievance_resolution_days}d_gt_{res_days}d")

    checkout_low = req.checkout_text.lower()
    for phrase in dp_phrases:
        if phrase in checkout_low:
            dp_flags.append(phrase)

    sla_compliant = len(violations) == 0 and len(dp_flags) == 0
    if not sla_compliant:
        action = "escalate_grievance_officer_and_issue_full_refund"
    elif eligible:
        action = "approve_standard_refund"
    else:
        action = "review_goodwill_store_credit"

    return RefundCaseResponse(
        case_id=req.case_id,
        eligible_for_refund=eligible,
        sla_compliant=sla_compliant,
        violations=violations,
        dark_pattern_flags=dp_flags,
        recommended_action=action,
    )
