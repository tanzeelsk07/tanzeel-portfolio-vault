"""Unified Coding-AI submission grader combining AST checks, hallucinated API scan, sandbox, and pass@k."""

from __future__ import annotations

import math

from ..schemas import CodeGradeRequest, CodeGradeResponse
from .api_grounding import scan_hallucinated_apis
from .ast_analyzer import analyze_code_static
from .sandbox import run_python_sandbox

_PENALTIES = {"CRITICAL": 35.0, "HIGH": 32.0, "MEDIUM": 10.0, "LOW": 4.0}


def compute_pass_at_k(n: int, c: int, k: int) -> float:
    """Compute exact unbiased pass@k = 1 - C(n-c, k) / C(n, k)."""
    if n <= 0 or k <= 0 or k > n:
        return 0.0
    if n - c < k:
        return 1.0
    return round(1.0 - (math.comb(n - c, k) / math.comb(n, k)), 4)


def grade_submission(req: CodeGradeRequest) -> CodeGradeResponse:
    """Grade code submission with static analysis, API grounding, and optional Python sandbox."""
    syntax_valid, cc, findings = analyze_code_static(req.code, language=req.language)
    hallucinated = scan_hallucinated_apis(req.code)

    score = 100.0
    for f in findings:
        score -= _PENALTIES.get(f.severity, 5.0)
    score -= 20.0 * len(hallucinated)

    executed = False
    exit_code: int | None = None
    stdout = ""
    stderr = ""
    timed_out = False

    has_blocking = any(f.severity in ("CRITICAL", "HIGH") for f in findings)
    has_critical = any(f.severity == "CRITICAL" for f in findings)
    if req.run_sandbox and req.language.lower() == "python" and req.test_code and syntax_valid and not has_critical:
        executed = True
        exit_code, stdout, stderr, timed_out = run_python_sandbox(
            req.code,
            req.test_code,
            timeout_s=req.timeout_s,
        )
        if timed_out or exit_code != 0:
            score -= 45.0

    score = max(0.0, min(100.0, round(score, 2)))
    passed = (
        syntax_valid
        and not has_blocking
        and len(hallucinated) == 0
        and (not executed or (exit_code == 0 and not timed_out))
        and score >= 70.0
    )

    return CodeGradeResponse(
        submission_id=req.submission_id,
        language=req.language.lower(),
        passed=passed,
        score=score,
        cyclomatic_complexity=cc,
        syntax_valid=syntax_valid,
        sandbox_executed=executed,
        sandbox_exit_code=exit_code,
        sandbox_stdout=stdout,
        sandbox_stderr=stderr,
        timed_out=timed_out,
        findings=findings,
        hallucinated_apis=hallucinated,
    )
