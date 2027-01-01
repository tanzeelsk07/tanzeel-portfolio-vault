"""Deterministic Indian e-commerce orders, noisy multi-intent tickets, refund/copy compliance, and attribution generator."""

from __future__ import annotations

import random
from typing import Any

_CHANNELS = ("upi", "meta_ads", "google_search", "email", "whatsapp_crm", "organic")
_COHORTS = ("2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12")

_TICKET_TEMPLATES: tuple[tuple[str, str], ...] = (
    ("DELIVERY_DELAY", "Order shipment delayed, tracking stuck at hub with no ETA"),
    ("WRONG_OR_DAMAGED_ITEM", "Received damaged broken item with missing part"),
    ("REFUND_PENDING", "Refund reversal still pending in bank settlement UTR"),
    ("FRAUD_OR_CHARGEBACK", "Unauthorized fraud chargeback unknown debit on card"),
    ("WARRANTY_CLAIM", "Warranty claim product stopped working need repair service center"),
    ("ACCOUNT_OR_PAYMENT", "Login OTP not arriving and UPI failed payment deducted"),
)

_AMBIGUOUS_NOISE = (
    ("DELIVERY_DELAY", "My shipment was late and now refund is pending since 6 days"),
    ("REFUND_PENDING", "Wrong item sent and I also want refund tracking update"),
    ("FRAUD_OR_CHARGEBACK", "Payment deducted twice during checkout retry please dispute"),
    ("ACCOUNT_OR_PAYMENT", "Payment deducted twice during checkout retry"),
)


def generate_orders(count: int, *, seed: int = 202707) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    orders: list[dict[str, Any]] = []
    n_customers = max(50, count // 3)
    for i in range(count):
        cid = f"cust-{(i % n_customers) + 1:05d}"
        c_idx = (i % n_customers) % len(_COHORTS)
        o_idx = min(len(_COHORTS) - 1, c_idx + rng.choice([0, 0, 1, 2]))
        gross = round(rng.uniform(499.0, 9999.0), 2)
        cogs = round(gross * rng.uniform(0.42, 0.58), 2)
        ship = round(rng.uniform(45.0, 140.0), 2)
        fee = round(gross * rng.uniform(0.012, 0.025), 2)
        mkt = round(gross * rng.uniform(0.06, 0.18), 2)
        orders.append(
            {
                "order_id": f"ORD-{i + 1:06d}",
                "customer_id": cid,
                "cohort_month": _COHORTS[c_idx],
                "order_month": _COHORTS[o_idx],
                "channel": _CHANNELS[i % len(_CHANNELS)],
                "gross_revenue_inr": gross,
                "cogs_inr": cogs,
                "shipping_inr": ship,
                "payment_fee_inr": fee,
                "marketing_spend_inr": mkt,
                "refunded": 1 if rng.random() < 0.08 else 0,
            }
        )
    return orders


def generate_tickets(count: int, *, seed: int = 202707) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []
    tiers = ("vip", "plus", "standard")
    for i in range(count):
        if i % 5 == 0:
            intent, body = _AMBIGUOUS_NOISE[i % len(_AMBIGUOUS_NOISE)]
            ambiguous = True
        else:
            intent, body = _TICKET_TEMPLATES[i % len(_TICKET_TEMPLATES)]
            ambiguous = False
        tier = tiers[i % len(tiers)]
        age = round(rng.uniform(2.0, 32.0), 1)
        load = round(rng.uniform(0.45, 1.45), 2)
        risk = round(rng.uniform(0.1, 0.85), 2)
        val = round(rng.uniform(350.0, 18000.0), 2)
        target_h = {"vip": 6.0, "plus": 12.0, "standard": 24.0}[tier]
        # Realistic noisy ground truth for SLA breach evaluation.
        true_breach = (age / target_h >= 0.85 and load >= 0.7) or (risk >= 0.72 and age / target_h >= 0.6)
        rows.append(
            {
                "ticket_id": f"TKT-{i + 1:05d}",
                "customer_tier": tier,
                "subject": f"Help with order #{10000 + i}",
                "body": body,
                "order_value_inr": val,
                "age_hours": age,
                "backlog_load_ratio": load,
                "historical_risk": risk,
                "expected_intent": intent,
                "expected_breach": true_breach,
                "ambiguous": ambiguous,
            }
        )
    return rows


def generate_journeys(count: int, *, seed: int = 202707) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    journeys: list[dict[str, Any]] = []
    for i in range(count):
        n_touches = rng.randint(1, 5)
        days = sorted((round(rng.uniform(0.1, 21.0), 1) for _ in range(n_touches)), reverse=True)
        tps = [
            {"channel": rng.choice(_CHANNELS), "days_before_conversion": d}
            for d in days
        ]
        journeys.append(
            {
                "journey_id": f"JRN-{i + 1:05d}",
                "conversion_revenue_inr": round(rng.uniform(799.0, 8500.0), 2),
                "touchpoints": tps,
            }
        )
    return journeys


def generate_compliance_cases() -> dict[str, list[dict[str, Any]]]:
    refund_cases = [
        {"case_id": "rf-1", "reason": "defective", "days_since_delivery": 10, "days_since_refund_request": 12, "merchant_refused_refund": True, "expect_compliant": False},
        {"case_id": "rf-2", "reason": "counterfeit", "days_since_delivery": 3, "days_since_refund_request": 4, "merchant_refused_refund": False, "expect_compliant": True},
        {"case_id": "rf-3", "reason": "delayed", "days_since_delivery": 2, "days_since_refund_request": 3, "cancellation_fee_pct": 15.0, "expect_compliant": False},
        {"case_id": "rf-4", "reason": "change_of_mind", "days_since_delivery": 4, "days_since_refund_request": 2, "expect_compliant": True},
        {"case_id": "rf-5", "reason": "delayed", "days_since_delivery": 5, "days_since_refund_request": 5, "checkout_text": "Only 1 left! hurry", "expect_compliant": False},
        {"case_id": "rf-6", "reason": "defective", "days_since_delivery": 14, "days_since_refund_request": 3, "grievance_ack_hours": 72.0, "expect_compliant": False},
        {"case_id": "rf-7", "reason": "defective", "days_since_delivery": 6, "days_since_refund_request": 3, "grievance_ack_hours": 12.0, "expect_compliant": True},
        {"case_id": "rf-8", "reason": "change_of_mind", "days_since_delivery": 15, "days_since_refund_request": 4, "expect_compliant": True},
    ]
    copy_cases = [
        {"copy_id": "cp-1", "text": "Offer expires in 30 seconds! Hurry only 2 left!", "expect_compliant": False},
        {"copy_id": "cp-2", "text": "Guaranteed lowest price across every store.", "expect_compliant": False},
        {"copy_id": "cp-3", "text": "Shop winter jackets starting at INR 1,499 with 7-day returns.", "expect_compliant": True},
        {"copy_id": "cp-4", "text": "Flat 90% off MRP slashed on seasonal stock.", "expect_compliant": True},
        {"copy_id": "cp-5", "text": "Free delivery* on eligible prepaid orders.", "expect_compliant": True},
        {"copy_id": "cp-6", "text": "Transparent UPI checkout with instant order confirmation.", "expect_compliant": True},
    ]
    return {"refund_cases": refund_cases, "copy_cases": copy_cases}
