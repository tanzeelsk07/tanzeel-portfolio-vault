"""Hypothesis property tests for attribution conservation, Bayesian bounds, SRM symmetry, and CM1>=CM2>=CM3."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from ecom_ops.marketing import analyze_ab_test, compute_attribution, compute_unit_economics
from ecom_ops.schemas import (
    AbTestRequest,
    AttributionModel,
    AttributionRequest,
    JourneyInput,
    TouchpointInput,
    UnitEconomicsRequest,
)


@given(
    model=st.sampled_from(list(AttributionModel)),
    rev=st.floats(min_value=1.0, max_value=50000.0),
    n_tp=st.integers(min_value=1, max_value=6),
)
@settings(max_examples=80, deadline=None)
def test_attribution_conserves_revenue(model: AttributionModel, rev: float, n_tp: int) -> None:
    channels = ["upi", "meta_ads", "google_search", "email", "whatsapp_crm", "organic"]
    tps = [TouchpointInput(channel=channels[i % len(channels)], days_before_conversion=float(n_tp - i)) for i in range(n_tp)]
    res = compute_attribution(AttributionRequest(model=model, journeys=[JourneyInput(journey_id="j1", conversion_revenue_inr=rev, touchpoints=tps)]))
    assert res.conservation_error < 1e-6


@given(
    cv=st.integers(min_value=20, max_value=5000),
    tv=st.integers(min_value=20, max_value=5000),
    cc_frac=st.floats(min_value=0.0, max_value=1.0),
    tc_frac=st.floats(min_value=0.0, max_value=1.0),
)
@settings(max_examples=60, deadline=None)
def test_ab_bayesian_bounds_and_srm_symmetry(cv: int, tv: int, cc_frac: float, tc_frac: float) -> None:
    cc = int(cv * cc_frac)
    tc = int(tv * tc_frac)
    r1 = analyze_ab_test(AbTestRequest(control_visitors=cv, control_conversions=cc, treatment_visitors=tv, treatment_conversions=tc))
    r2 = analyze_ab_test(AbTestRequest(control_visitors=tv, control_conversions=tc, treatment_visitors=cv, treatment_conversions=cc))
    assert 0.0 <= r1.bayes_prob_treatment_wins <= 1.0
    assert 0.0 <= r1.srm_p_value <= 1.0
    assert abs(r1.srm_p_value - r2.srm_p_value) < 1e-6


@given(
    gross=st.floats(min_value=0.0, max_value=1_000_000.0),
    refunds=st.floats(min_value=0.0, max_value=100_000.0),
    cogs=st.floats(min_value=0.0, max_value=200_000.0),
    ship=st.floats(min_value=0.0, max_value=50_000.0),
    fee=st.floats(min_value=0.0, max_value=20_000.0),
    mkt=st.floats(min_value=0.0, max_value=100_000.0),
)
@settings(max_examples=80, deadline=None)
def test_unit_economics_margin_monotonicity(
    gross: float, refunds: float, cogs: float, ship: float, fee: float, mkt: float
) -> None:
    ue = compute_unit_economics(
        UnitEconomicsRequest(
            gross_revenue_inr=gross, refunds_inr=refunds, cogs_inr=cogs,
            shipping_inr=ship, payment_fee_inr=fee, marketing_spend_inr=mkt,
        )
    )
    assert ue.cm1_inr + 1e-2 >= ue.cm2_inr
    assert ue.cm2_inr + 1e-2 >= ue.cm3_inr
