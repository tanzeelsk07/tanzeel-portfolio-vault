"""Coding-AI submission grader: AST analysis, hallucinated API scan, sandboxed pytest runner, pass@k."""

from .api_grounding import scan_hallucinated_apis
from .ast_analyzer import analyze_code_static
from .grader import compute_pass_at_k, grade_submission
from .sandbox import run_python_sandbox

__all__ = [
    "analyze_code_static",
    "compute_pass_at_k",
    "grade_submission",
    "run_python_sandbox",
    "scan_hallucinated_apis",
]
