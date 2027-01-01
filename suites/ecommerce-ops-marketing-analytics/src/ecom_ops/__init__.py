"""ecommerce-ops-marketing-analytics: Support SLA, Consumer Rights, Attribution, A/B & DuckDB warehouse."""

from __future__ import annotations

__version__ = "3.0.0"

from .marketing import analyze_ab_test, audit_marketing_copy, compute_attribution, compute_unit_economics
from .support import classify_ticket, evaluate_refund_case, predict_sla_breach

__all__ = [
    "__version__",
    "analyze_ab_test",
    "audit_marketing_copy",
    "classify_ticket",
    "compute_attribution",
    "compute_unit_economics",
    "evaluate_refund_case",
    "predict_sla_breach",
]
