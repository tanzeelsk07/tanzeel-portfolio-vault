"""multilingual-ai-eval-annotation: RLHF evaluation, IAA, Coding-AI grader, and EN/HI/MR NLP toolkit."""

from __future__ import annotations

__version__ = "3.0.0"

from .annotation import (
    adjudicate_votes,
    cohens_kappa,
    compute_confusion_metrics,
    compute_iaa_summary,
    fleiss_kappa,
    krippendorff_alpha,
    rank_pairwise_votes,
    score_rubric,
)
from .coding_grader import compute_pass_at_k, grade_submission
from .multilingual import audit_multilingual, normalize_text, profile_script

__all__ = [
    "__version__",
    "adjudicate_votes",
    "audit_multilingual",
    "cohens_kappa",
    "compute_confusion_metrics",
    "compute_iaa_summary",
    "compute_pass_at_k",
    "fleiss_kappa",
    "grade_submission",
    "krippendorff_alpha",
    "normalize_text",
    "profile_script",
    "rank_pairwise_votes",
    "score_rubric",
]
