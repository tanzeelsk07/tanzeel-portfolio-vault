"""Tests for 5-model multi-touch attribution, A/B experimentation, SRM, MDE, and unit economics."""

from __future__ import annotations

import pytest

from ecom_ops.exceptions import ValidationInputError
from ecom_ops.marketing import (
    analyze_ab_test,
    calculate_sample_size_mde,
    compute_attribution,
    compute_unit_economics,
)
from ecom_ops.schemas import (
    AbTestRequest,
    AttributionModel,
    AttributionRequest,
    JourneyInput,
    TouchpointInput,
    UnitEconomicsRequest,
)


def test_all_five_attribution_models_conserve_revenue() -> None:
    journeys = [
        JourneyInput(journey_id="j1", conversion_revenue_inr=1000.0, touchpoints=[TouchpointInput(channel="upi", days_before_conversion=0.1)]),
        JourneyInput(
            journey_id="j2", conversion_revenue_inr=2000.0,
            touchpoints=[TouchpointInput(channel="meta_ads", days_before_conversion=10.0), TouchpointInput(channel="upi", days_before_conversion=1.0)],
        ),
        JourneyInput(
            journey_id="j3", conversion_revenue_inr=3000.0,
            touchpoints=[
                TouchpointInput(channel="meta_ads", days_before_conversion=12.0),
                TouchpointInput(channel="email", days_before_conversion=5.0),
                TouchpointInput(channel="google_search", days_before_conversion=2.0),
                TouchpointInput(channel="upi", days_before_conversion=0.2),
            ],
        ),
    ]
    for model in AttributionModel:
        res = compute_attribution(AttributionRequest(model=model, journeys=journeys))
        assert res.conservation_error < 1e-9
        assert res.attributed_sum_inr == 6000.0


def test_ab_test_srm_welch_and_mde() -> None:
    sig = analyze_ab_test(
        AbTestRequest(
            experiment_id="e1", control_visitors=5000, control_conversions=200,
            treatment_visitors=5000, treatment_conversions=290,
            control_values=[100.0, 120.0, 110.0, 95.0],
            treatment_values=[140.0, 155.0, 148.0, 160.0],
        )
    )
    assert sig.significant_alpha_05 and not sig.srm_detected
    assert sig.bayes_prob_treatment_wins > 0.99
    assert sig.welch_t_stat is not None and sig.welch_p_value is not None

    srm = analyze_ab_test(AbTestRequest(control_visitors=4600, control_conversions=200, treatment_visitors=5400, treatment_conversions=240))
    assert srm.srm_detected

    flat_w = analyze_ab_test(
        AbTestRequest(control_visitors=100, control_conversions=0, treatment_visitors=100, treatment_conversions=0, control_values=[5.0], treatment_values=[5.0])
    )
    assert flat_w.welch_p_value == 1.0

    with pytest.raises(ValidationInputError):
        analyze_ab_test(AbTestRequest(control_visitors=10, control_conversions=12, treatment_visitors=10, treatment_conversions=5))

    n = calculate_sample_size_mde(0.05, 0.20)
    assert n > 1000
    with pytest.raises(ValidationInputError):
        calculate_sample_size_mde(0.0, 0.2)


def test_unit_economics_waterfall() -> None:
    ue = compute_unit_economics(
        UnitEconomicsRequest(
            gross_revenue_inr=100000.0, refunds_inr=5000.0, cogs_inr=45000.0,
            shipping_inr=6000.0, payment_fee_inr=1900.0, marketing_spend_inr=15000.0, new_customers=50,
        )
    )
    assert ue.net_revenue_inr == 95000.0
    assert ue.cm1_inr >= ue.cm2_inr >= ue.cm3_inr
    assert ue.cac_inr == 300.0 and ue.ltv_cac_ratio > 0

    zero_rev = compute_unit_economics(UnitEconomicsRequest(gross_revenue_inr=0.0))
    assert zero_rev.cm3_margin_pct == 0.0 and zero_rev.ltv_cac_ratio == 0.0
