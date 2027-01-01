"""Tests for ticket triage, SLA breach prediction, refund policy, and marketing copy compliance."""

from __future__ import annotations

from pathlib import Path

import pytest

from ecom_ops.exceptions import PolicyNotFoundError
from ecom_ops.marketing import audit_marketing_copy
from ecom_ops.schemas import (
    CopyAuditRequest,
    RefundCaseRequest,
    SlaTicketInput,
    TicketIntent,
    TriageRequest,
    UrgencyLevel,
)
from ecom_ops.support import classify_ticket, evaluate_refund_case, load_policy_yaml, predict_sla_breach

POLICIES_DIR = Path(__file__).resolve().parents[1] / "policies"


def test_ticket_triage_and_urgency() -> None:
    fraud = classify_ticket(TriageRequest(body="Unauthorized fraud chargeback unknown debit", customer_tier="vip", order_value_inr=15000))
    assert fraud.intent == TicketIntent.FRAUD_OR_CHARGEBACK and fraud.urgency == UrgencyLevel.P1_CRITICAL

    refund = classify_ticket(TriageRequest(body="Order delayed and refund reversal pending UTR", customer_tier="standard", order_value_inr=6000))
    assert refund.urgency == UrgencyLevel.P2_HIGH and refund.secondary_intent is not None

    deliv = classify_ticket(TriageRequest(body="Where is my order shipment tracking", customer_tier="plus"))
    assert deliv.intent == TicketIntent.DELIVERY_DELAY and deliv.urgency == UrgencyLevel.P3_MEDIUM

    unknown = classify_ticket(TriageRequest(body="hello there general inquiry", customer_tier="standard"))
    assert unknown.confidence == 0.25 and unknown.urgency == UrgencyLevel.P4_LOW


def test_sla_prediction_branches() -> None:
    hot = predict_sla_breach(
        SlaTicketInput(
            ticket_id="s1", customer_tier="vip", intent=TicketIntent.FRAUD_OR_CHARGEBACK,
            age_hours=6.0, backlog_load_ratio=1.3, order_value_inr=18000, historical_risk=0.8,
        )
    )
    assert hot.will_breach and hot.escalate and len(hot.reason_codes) == 5

    cool = predict_sla_breach(
        SlaTicketInput(ticket_id="s2", customer_tier="standard", age_hours=1.0, backlog_load_ratio=0.4, historical_risk=0.1)
    )
    assert not cool.will_breach and not cool.escalate and cool.reason_codes == []


def test_refund_policy_and_copy_compliance() -> None:
    with pytest.raises(PolicyNotFoundError):
        load_policy_yaml(POLICIES_DIR, "does_not_exist")

    bad_rf = evaluate_refund_case(
        RefundCaseRequest(
            case_id="rf1", reason="defective", days_since_delivery=10, days_since_refund_request=12,
            cancellation_fee_pct=15.0, merchant_refused_refund=True,
            grievance_ack_hours=72.0, grievance_resolution_days=40,
            checkout_text="Only 1 left! hurry",
        ),
        POLICIES_DIR,
    )
    assert bad_rf.eligible_for_refund and not bad_rf.sla_compliant
    assert len(bad_rf.violations) == 5 and len(bad_rf.dark_pattern_flags) == 1

    ok_rf = evaluate_refund_case(RefundCaseRequest(case_id="rf2", reason="counterfeit", days_since_delivery=2, days_since_refund_request=2), POLICIES_DIR)
    assert ok_rf.sla_compliant and ok_rf.recommended_action == "approve_standard_refund"

    late_com = evaluate_refund_case(RefundCaseRequest(case_id="rf3", reason="change_of_mind", days_since_delivery=20, days_since_refund_request=2), POLICIES_DIR)
    assert not late_com.eligible_for_refund and late_com.recommended_action == "review_goodwill_store_credit"

    bad_cp = audit_marketing_copy(CopyAuditRequest(text="Offer expires in 30 seconds! Guaranteed lowest price! Flat 90% off! Free delivery*"), POLICIES_DIR)
    assert not bad_cp.compliant and bad_cp.block_count == 2 and bad_cp.warn_count == 2

    ok_cp = audit_marketing_copy(CopyAuditRequest(text="Transparent UPI checkout with 7-day returns."), POLICIES_DIR)
    assert ok_cp.compliant and ok_cp.violations == []
