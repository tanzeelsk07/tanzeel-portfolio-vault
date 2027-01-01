"""Multi-touch attribution engine with exact revenue conservation across 5 models."""

from __future__ import annotations

import math
from collections import defaultdict

from ..schemas import AttributionModel, AttributionRequest, AttributionResponse, JourneyInput


def _journey_weights(journey: JourneyInput, model: AttributionModel, half_life_days: float) -> list[float]:
    n = len(journey.touchpoints)
    if n == 1:
        return [1.0]
    if model == AttributionModel.FIRST_TOUCH:
        return [1.0] + [0.0] * (n - 1)
    if model == AttributionModel.LAST_TOUCH:
        return [0.0] * (n - 1) + [1.0]
    if model == AttributionModel.LINEAR:
        return [1.0 / n] * n
    if model == AttributionModel.TIME_DECAY:
        raw = [math.pow(0.5, tp.days_before_conversion / half_life_days) for tp in journey.touchpoints]
        total_w = sum(raw)
        return [w / total_w for w in raw] if total_w > 0.0 else [1.0 / n] * n
    # Position-based (U-Shaped 40/20/40)
    if n == 2:
        return [0.5, 0.5]
    mid_w = 0.2 / (n - 2)
    return [0.4] + [mid_w] * (n - 2) + [0.4]


def compute_attribution(req: AttributionRequest) -> AttributionResponse:
    """Compute channel-level revenue strictly conserving total journey revenue."""
    totals: dict[str, float] = defaultdict(float)
    total_rev = 0.0

    for journey in req.journeys:
        rev = float(journey.conversion_revenue_inr)
        total_rev += rev
        weights = _journey_weights(journey, req.model, req.half_life_days)
        for tp, w in zip(journey.touchpoints, weights, strict=True):
            totals[tp.channel] += rev * w

    attributed_sum = sum(totals.values())
    error = abs(attributed_sum - total_rev)
    return AttributionResponse(
        model=req.model,
        total_revenue_inr=round(total_rev, 4),
        attributed_sum_inr=round(attributed_sum, 4),
        conservation_error=error,
        by_channel={k: round(v, 4) for k, v in sorted(totals.items(), key=lambda kv: -kv[1])},
    )
