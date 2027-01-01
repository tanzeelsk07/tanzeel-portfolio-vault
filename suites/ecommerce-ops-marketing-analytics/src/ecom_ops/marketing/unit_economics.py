"""Unit economics (CM1 / CM2 / CM3), CAC, and LTV modeling."""

from __future__ import annotations

from ..schemas import UnitEconomicsRequest, UnitEconomicsResponse


def compute_unit_economics(req: UnitEconomicsRequest) -> UnitEconomicsResponse:
    """Compute CM1 >= CM2 >= CM3 contribution margins, CAC, estimated LTV, and LTV/CAC ratio."""
    net_rev = req.gross_revenue_inr - req.refunds_inr
    cm1 = net_rev - req.cogs_inr
    cm2 = cm1 - req.shipping_inr - req.payment_fee_inr
    cm3 = cm2 - req.marketing_spend_inr
    cm3_pct = (cm3 / net_rev * 100.0) if net_rev > 0.0 else 0.0
    cac = req.marketing_spend_inr / req.new_customers
    ltv = (cm2 / req.new_customers) * req.repeat_multiplier
    ltv_cac = ltv / cac if cac > 0.0 else 0.0
    return UnitEconomicsResponse(
        net_revenue_inr=round(net_rev, 2),
        cm1_inr=round(cm1, 2),
        cm2_inr=round(cm2, 2),
        cm3_inr=round(cm3, 2),
        cm3_margin_pct=round(cm3_pct, 2),
        cac_inr=round(cac, 2),
        estimated_ltv_inr=round(ltv, 2),
        ltv_cac_ratio=round(ltv_cac, 3),
    )
