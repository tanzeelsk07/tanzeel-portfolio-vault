"""Explainable multi-class ticket intent & urgency classifier with queue routing."""

from __future__ import annotations

import re

from ..schemas import TicketIntent, TriageRequest, TriageResponse, UrgencyLevel

_INTENT_LEXICONS: dict[TicketIntent, tuple[tuple[str, float], ...]] = {
    TicketIntent.DELIVERY_DELAY: (
        ("delayed", 2.0), ("late", 1.8), ("not delivered", 2.8), ("stuck", 2.0),
        ("tracking", 1.4), ("courier", 1.5), ("eta", 1.4), ("where is my order", 3.0),
        ("shipment", 1.2), ("dispatch", 1.2),
    ),
    TicketIntent.WRONG_OR_DAMAGED_ITEM: (
        ("damaged", 2.6), ("broken", 2.5), ("wrong item", 3.0), ("missing part", 2.5),
        ("fake", 2.0), ("counterfeit", 2.2), ("defective", 2.6), ("cracked", 2.4),
        ("different product", 2.6), ("opened seal", 2.2),
    ),
    TicketIntent.REFUND_PENDING: (
        ("refund", 2.6), ("money back", 2.6), ("reversal", 2.0), ("pending", 1.5),
        ("settlement", 1.8), ("credited", 1.5), ("utr", 1.8), ("rrn", 1.8),
        ("return pickup", 1.6),
    ),
    TicketIntent.FRAUD_OR_CHARGEBACK: (
        ("fraud", 3.2), ("unauthorized", 3.2), ("chargeback", 3.2), ("scam", 2.6),
        ("stolen card", 3.2), ("cyber cell", 2.8), ("dispute", 2.0), ("unknown debit", 3.0),
    ),
    TicketIntent.WARRANTY_CLAIM: (
        ("warranty", 3.2), ("service center", 2.4), ("repair", 2.0), ("replacement under", 2.6),
        ("guarantee", 1.6), ("stopped working", 2.2), ("invoice copy", 1.4),
    ),
    TicketIntent.ACCOUNT_OR_PAYMENT: (
        ("login", 2.5), ("otp", 2.5), ("password", 2.5), ("account locked", 2.8),
        ("payment failed", 2.6), ("upi failed", 2.6), ("card declined", 2.6), ("deducted", 1.6),
    ),
}

_QUEUE_MAP: dict[TicketIntent, str] = {
    TicketIntent.DELIVERY_DELAY: "logistics_ops",
    TicketIntent.WRONG_OR_DAMAGED_ITEM: "returns_qa",
    TicketIntent.REFUND_PENDING: "fintech_reconciliation",
    TicketIntent.FRAUD_OR_CHARGEBACK: "risk_and_trust",
    TicketIntent.WARRANTY_CLAIM: "vendor_warranty",
    TicketIntent.ACCOUNT_OR_PAYMENT: "payments_support",
}


def classify_ticket(req: TriageRequest) -> TriageResponse:
    """Classify customer support ticket intent, confidence, urgency tier, and routing queue."""
    text = f"{req.subject} {req.body}".lower()
    scores: dict[TicketIntent, float] = {}
    hits: dict[TicketIntent, list[str]] = {}

    for intent, cues in _INTENT_LEXICONS.items():
        total = 0.0
        matched: list[str] = []
        for phrase, weight in cues:
            if re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text):
                total += weight
                matched.append(phrase)
        scores[intent] = total
        hits[intent] = matched

    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0].value))
    best_intent, best_score = ranked[0]
    if best_score <= 0.0:
        best_intent = TicketIntent.ACCOUNT_OR_PAYMENT
        confidence = 0.25
        secondary = None
        matched_signals: list[str] = []
    else:
        sum_scores = sum(v for v in scores.values() if v > 0.0)
        confidence = round(min(0.98, best_score / max(1e-6, sum_scores)), 4)
        secondary = ranked[1][0] if ranked[1][1] >= 1.5 else None
        matched_signals = hits[best_intent]

    tier = req.customer_tier.strip().lower()
    if best_intent == TicketIntent.FRAUD_OR_CHARGEBACK or (tier == "vip" and req.order_value_inr >= 10000):
        urgency = UrgencyLevel.P1_CRITICAL
    elif best_intent in (TicketIntent.REFUND_PENDING, TicketIntent.WRONG_OR_DAMAGED_ITEM) or req.order_value_inr >= 5000:
        urgency = UrgencyLevel.P2_HIGH
    elif tier == "plus" or best_intent == TicketIntent.DELIVERY_DELAY:
        urgency = UrgencyLevel.P3_MEDIUM
    else:
        urgency = UrgencyLevel.P4_LOW

    return TriageResponse(
        ticket_id=req.ticket_id,
        intent=best_intent,
        confidence=confidence,
        urgency=urgency,
        queue=_QUEUE_MAP[best_intent],
        matched_signals=matched_signals,
        secondary_intent=secondary,
    )
