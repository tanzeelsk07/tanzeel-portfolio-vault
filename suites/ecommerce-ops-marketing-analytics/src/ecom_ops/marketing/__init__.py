"""Marketing analytics: multi-touch attribution, frequentist/Bayesian A/B + SRM, unit economics, compliance."""

from .attribution import compute_attribution
from .compliance import audit_marketing_copy
from .experimentation import analyze_ab_test, calculate_sample_size_mde
from .unit_economics import compute_unit_economics

__all__ = [
    "analyze_ab_test",
    "audit_marketing_copy",
    "calculate_sample_size_mde",
    "compute_attribution",
    "compute_unit_economics",
]
