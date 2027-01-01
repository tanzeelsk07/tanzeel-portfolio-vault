"""Frequentist (z-test, Welch t-test, MDE/power, SRM chi2) and Bayesian Beta-Binomial A/B engine."""

from __future__ import annotations

import math
import random

from ..exceptions import ValidationInputError
from ..schemas import AbTestRequest, AbTestResponse


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _chi2_df1_pvalue(chi2_val: float) -> float:
    # For df=1, chi2 = Z^2 so p = erfc(sqrt(chi2 / 2)).
    if chi2_val <= 0.0:
        return 1.0
    return math.erfc(math.sqrt(chi2_val / 2.0))


def _welch_t_test(a: list[float], b: list[float]) -> tuple[float, float]:
    na, nb = len(a), len(b)
    if na < 2 or nb < 2:
        return 0.0, 1.0
    ma = sum(a) / na
    mb = sum(b) / nb
    va = sum((x - ma) ** 2 for x in a) / (na - 1)
    vb = sum((x - mb) ** 2 for x in b) / (nb - 1)
    se = math.sqrt((va / na) + (vb / nb))
    if se <= 1e-12:
        return 0.0, 1.0
    t_stat = (mb - ma) / se
    p_val = 2.0 * (1.0 - _norm_cdf(abs(t_stat)))
    return round(t_stat, 4), round(p_val, 6)


def _bayesian_beta_binomial(
    c_conv: int,
    c_vis: int,
    t_conv: int,
    t_vis: int,
    *,
    draws: int = 2000,
    seed: int = 202707,
) -> tuple[float, float]:
    rng = random.Random(seed)
    a_c, b_c = 1.0 + c_conv, 1.0 + max(0, c_vis - c_conv)
    a_t, b_t = 1.0 + t_conv, 1.0 + max(0, t_vis - t_conv)
    wins = 0
    loss_sum = 0.0
    for _ in range(draws):
        pc = rng.betavariate(a_c, b_c)
        pt = rng.betavariate(a_t, b_t)
        if pt > pc:
            wins += 1
        else:
            loss_sum += pc - pt
    return round(wins / draws, 4), round(loss_sum / draws, 6)


def calculate_sample_size_mde(
    baseline_rate: float,
    mde_relative: float,
    *,
    alpha: float = 0.05,
    power: float = 0.80,
) -> int:
    """Compute required sample size per arm for a two-sided two-proportion z-test."""
    if not (0.0 < baseline_rate < 1.0) or mde_relative <= 0.0:
        raise ValidationInputError("baseline_rate must be in (0, 1) and mde_relative > 0.")
    p1 = baseline_rate
    p2 = min(0.999, p1 * (1.0 + mde_relative))
    z_alpha = 1.96 if abs(alpha - 0.05) < 1e-6 else 2.576
    z_beta = 0.8416 if abs(power - 0.80) < 1e-6 else 1.2816
    p_bar = 0.5 * (p1 + p2)
    num = (z_alpha * math.sqrt(2.0 * p_bar * (1.0 - p_bar)) + z_beta * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))) ** 2
    den = (p2 - p1) ** 2
    return int(math.ceil(num / max(1e-12, den)))


def analyze_ab_test(req: AbTestRequest) -> AbTestResponse:
    """Run two-proportion z-test, SRM chi-square check, Bayesian Beta-Binomial, and optional Welch t-test."""
    if req.control_conversions > req.control_visitors or req.treatment_conversions > req.treatment_visitors:
        raise ValidationInputError("Conversions cannot exceed visitors.")

    p_c = req.control_conversions / req.control_visitors
    p_t = req.treatment_conversions / req.treatment_visitors
    diff = p_t - p_c
    rel_lift = diff / max(1e-9, p_c) if p_c > 0 else 0.0

    pooled = (req.control_conversions + req.treatment_conversions) / (req.control_visitors + req.treatment_visitors)
    se_pool = math.sqrt(max(1e-12, pooled * (1.0 - pooled) * (1.0 / req.control_visitors + 1.0 / req.treatment_visitors)))
    z_stat = diff / se_pool
    p_val = 2.0 * (1.0 - _norm_cdf(abs(z_stat)))

    se_unpool = math.sqrt(
        (p_c * (1.0 - p_c)) / req.control_visitors + (p_t * (1.0 - p_t)) / req.treatment_visitors
    )
    ci_low = diff - 1.96 * se_unpool
    ci_high = diff + 1.96 * se_unpool

    total_v = req.control_visitors + req.treatment_visitors
    exp_t = total_v * req.expected_traffic_ratio
    exp_c = total_v * (1.0 - req.expected_traffic_ratio)
    srm_chi2 = ((req.control_visitors - exp_c) ** 2) / max(1e-9, exp_c) + (
        (req.treatment_visitors - exp_t) ** 2
    ) / max(1e-9, exp_t)
    srm_p = _chi2_df1_pvalue(srm_chi2)

    bayes_p, bayes_loss = _bayesian_beta_binomial(
        req.control_conversions,
        req.control_visitors,
        req.treatment_conversions,
        req.treatment_visitors,
    )

    welch_t: float | None = None
    welch_p: float | None = None
    if req.control_values is not None and req.treatment_values is not None:
        welch_t, welch_p = _welch_t_test(req.control_values, req.treatment_values)

    return AbTestResponse(
        experiment_id=req.experiment_id,
        control_rate=round(p_c, 6),
        treatment_rate=round(p_t, 6),
        relative_lift=round(rel_lift, 4),
        z_stat=round(z_stat, 4),
        p_value=round(p_val, 6),
        ci_95_low=round(ci_low, 6),
        ci_95_high=round(ci_high, 6),
        significant_alpha_05=p_val < 0.05,
        srm_chi2=round(srm_chi2, 4),
        srm_p_value=round(srm_p, 6),
        srm_detected=srm_p < 0.01,
        bayes_prob_treatment_wins=bayes_p,
        bayes_expected_loss_treatment=bayes_loss,
        welch_t_stat=welch_t,
        welch_p_value=welch_p,
    )
