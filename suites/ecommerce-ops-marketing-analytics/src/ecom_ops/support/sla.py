"""SLA breach predictor and escalation risk scorer."""

from __future__ import annotations

import math

from ..schemas import SlaPrediction, SlaTicketInput, TicketIntent

_BASE_SLA_HOURS: dict[str, float] = {
    "vip": 6.0,
    "plus": 12.0,
    "standard": 24.0,
}

_INTENT_PRESSURE: dict[TicketIntent, float] = {
    TicketIntent.FRAUD_OR_CHARGEBACK: 0.9,
    TicketIntent.REFUND_PENDING: 0.55,
    TicketIntent.WRONG_OR_DAMAGED_ITEM: 0.45,
    TicketIntent.DELIVERY_DELAY: 0.35,
    TicketIntent.ACCOUNT_OR_PAYMENT: 0.4,
    TicketIntent.WARRANTY_CLAIM: 0.25,
}


def predict_sla_breach(ticket: SlaTicketInput) -> SlaPrediction:
    """Predict SLA breach probability via calibrated logistic risk model with reason codes."""
    tier = ticket.customer_tier.strip().lower()
    sla_target = _BASE_SLA_HOURS.get(tier, 24.0)
    age_ratio = ticket.age_hours / max(1.0, sla_target)
    value_boost = min(0.8, ticket.order_value_inr / 25000.0)
    intent_p = _INTENT_PRESSURE.get(ticket.intent, 0.3)

    logit = (
        -3.9
        + 3.2 * age_ratio
        + 1.35 * max(0.0, ticket.backlog_load_ratio - 0.5)
        + 1.9 * ticket.historical_risk
        + 0.4 * intent_p
        + 0.25 * value_boost
    )
    prob = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, logit))))
    prob_r = round(prob, 4)

    reasons: list[str] = []
    if age_ratio >= 0.75:
        reasons.append("age_near_or_past_sla")
    if ticket.backlog_load_ratio >= 1.1:
        reasons.append("high_queue_backlog")
    if ticket.historical_risk >= 0.55:
        reasons.append("elevated_historical_risk")
    if ticket.order_value_inr >= 10000:
        reasons.append("high_value_order")
    if ticket.intent == TicketIntent.FRAUD_OR_CHARGEBACK:
        reasons.append("fraud_priority_escalation")

    return SlaPrediction(
        ticket_id=ticket.ticket_id,
        sla_target_hours=sla_target,
        age_hours=ticket.age_hours,
        breach_probability=prob_r,
        will_breach=prob_r >= 0.65,
        escalate=prob_r >= 0.78 or ticket.intent == TicketIntent.FRAUD_OR_CHARGEBACK,
        reason_codes=reasons,
    )
