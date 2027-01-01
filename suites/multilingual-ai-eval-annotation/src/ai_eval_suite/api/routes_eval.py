"""Coding-AI grading, EN/HI/MR multilingual auditing, and consolidated evaluation pipeline endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..coding_grader import grade_submission
from ..metrics import METRICS
from ..multilingual import audit_multilingual
from ..pipelines import (
    estimate_token_budget,
    get_compile_loop_trace,
    get_memory_tier_spec,
    inspect_prompt_guardrails,
    run_regression_matrix,
    run_review_pipeline,
)
from ..schemas import (
    CodeGradeRequest,
    CodeGradeResponse,
    GuardrailRequest,
    GuardrailResponse,
    MultilingualAuditRequest,
    MultilingualAuditResponse,
    TokenBudgetRequest,
    TokenBudgetResponse,
)
from ..storage import AnnotationStore
from .dependencies import get_store

router = APIRouter(prefix="/v1", tags=["coding-multilingual-pipelines"])


@router.post("/coding/grade", response_model=CodeGradeResponse)
def grade_code_endpoint(
    req: CodeGradeRequest,
    store: AnnotationStore = Depends(get_store),
) -> CodeGradeResponse:
    res = grade_submission(req)
    store.save_coding_report(res)
    METRICS.record_code_grade(passed=res.passed)
    return res


@router.post("/multilingual/audit", response_model=MultilingualAuditResponse)
def multilingual_endpoint(req: MultilingualAuditRequest) -> MultilingualAuditResponse:
    res = audit_multilingual(req)
    METRICS.record_multilingual(res.source.detected_language.value)
    return res


@router.post("/pipelines/guardrails", response_model=GuardrailResponse)
def guardrails_endpoint(req: GuardrailRequest) -> GuardrailResponse:
    return inspect_prompt_guardrails(req.text)


@router.post("/pipelines/token-budget", response_model=TokenBudgetResponse)
def token_budget_endpoint(req: TokenBudgetRequest) -> TokenBudgetResponse:
    return estimate_token_budget(req)


@router.get("/pipelines/review-trace")
def review_trace_endpoint(snippet: str = "AActor* CachedTarget;") -> dict[str, Any]:
    return {"stages": run_review_pipeline(snippet)}


@router.get("/pipelines/regression-matrix")
def regression_matrix_endpoint() -> dict[str, Any]:
    return run_regression_matrix(40)


@router.get("/pipelines/meta")
def pipelines_meta_endpoint() -> dict[str, Any]:
    return {
        "compile_loop": get_compile_loop_trace(),
        "memory_tiers": get_memory_tier_spec(),
    }
