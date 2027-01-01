"""Hypothesis property-based tests verifying parser, similarity, risk, and ledger invariants."""

from __future__ import annotations

from datetime import datetime, timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from upi_reconciler.engine import ReconciliationEngine, merchant_similarity, score_anomaly
from upi_reconciler.models import BankSettlement, UpiTransaction
from upi_reconciler.parsers import parse_inr_amount
from upi_reconciler.schemas import ReconciliationConfigSchema


@given(st.decimals(min_value=-10_000_000, max_value=10_000_000, places=2, allow_nan=False, allow_infinity=False))
@settings(max_examples=80)
def test_parse_inr_amount_roundtrip(val: object) -> None:
    expected = round(float(val), 2)  # type: ignore[arg-type]
    assert parse_inr_amount(f"₹{expected:,.2f}") == expected


@given(st.text(max_size=40), st.text(max_size=40))
@settings(max_examples=80)
def test_merchant_similarity_bounded(a: str, b: str) -> None:
    score = merchant_similarity(a, b)
    assert 0.0 <= score <= 1.0


@given(
    st.floats(min_value=0.0, max_value=500_000.0, allow_nan=False, allow_infinity=False),
    st.floats(min_value=0.0, max_value=50_000.0, allow_nan=False, allow_infinity=False),
    st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=60)
def test_risk_score_always_clamped(amt: float, delta: float, lag: float) -> None:
    res = score_anomaly("PENDING_VS_SETTLED", amount=amt, amount_delta=delta, lag_hours=lag)
    assert 0 <= res.score <= 100
    assert len(res.reason_codes) >= 1


@given(st.lists(st.floats(min_value=1.0, max_value=25_000.0, allow_nan=False, allow_infinity=False), min_size=1, max_size=25))
@settings(max_examples=40)
def test_reconciliation_conservation_and_idempotent_batch_id(amounts: list[float]) -> None:
    base = datetime(2026, 10, 1, 9, 0)
    upi = [
        UpiTransaction(
            tx_id=f"H-{i}",
            ref_id=f"HR-{i}",
            tx_date=base + timedelta(hours=i),
            merchant=f"Merchant-{i}",
            category="General",
            tx_type="REFUND" if i % 5 == 0 else "DEBIT",
            status="COMPLETED",
            amount=round(a, 2),
        )
        for i, a in enumerate(amounts)
    ]
    bank = [
        BankSettlement(
            bank_id=f"HB-{i}",
            ref_id=f"HR-{i}",
            tx_date=base + timedelta(hours=i, minutes=15),
            status="SETTLED",
            amount=round(a, 2),
        )
        for i, a in enumerate(amounts)
    ]
    engine = ReconciliationEngine(ReconciliationConfigSchema(enable_split_matching=False, enable_fuzzy_matching=False))
    r1 = engine.run(upi, bank)
    r2 = engine.run(upi, bank)
    assert r1.batch_id == r2.batch_id
    s = r1.summary
    assert round(float(str(s["gross_spend"])) - float(str(s["total_refunds"])), 2) == float(str(s["net_spend"]))
    assert s["clean_matches"] == len(amounts)
