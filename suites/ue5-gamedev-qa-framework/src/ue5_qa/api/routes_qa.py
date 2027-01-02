"""Telemetry, build regression CI, UEFN audit, and C++/Verse rubric routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from ue5_qa.api.dependencies import get_metrics
from ue5_qa.exceptions import RubricInputError, TraceParseError, UefnManifestError
from ue5_qa.metrics import MetricsRegistry
from ue5_qa.regression.comparator import compare_builds
from ue5_qa.rubric_grader.grader import grade_submission
from ue5_qa.rubric_grader.rules import get_rules_by_language
from ue5_qa.schemas import (
    RegressionReport,
    RegressionRequest,
    RubricGradeReport,
    RubricGradeRequest,
    RubricLanguage,
    RubricRule,
    TelemetryAnalyzeRequest,
    TelemetryReport,
    UefnAuditReport,
    UefnAuditRequest,
)
from ue5_qa.telemetry.analyzer import analyze_frames
from ue5_qa.telemetry.uefn_audit import audit_uefn_island

router = APIRouter(prefix="/v1", tags=["qa"])


@router.post("/telemetry/analyze", response_model=TelemetryReport)
def telemetry_analyze(
    req: TelemetryAnalyzeRequest,
    metrics: Annotated[MetricsRegistry, Depends(get_metrics)],
) -> TelemetryReport:
    try:
        report = analyze_frames(
            req.frames,
            build_id=req.build_id,
            budget_60_ms=req.budget_60_ms,
            budget_120_ms=req.budget_120_ms,
            hitch_multiplier=req.hitch_multiplier,
            max_draw_calls_budget=req.max_draw_calls_budget,
            max_overdraw_budget=req.max_overdraw_budget,
        )
    except TraceParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    metrics.record_frames(report.frame_count)
    return report


@router.post("/regression/compare", response_model=RegressionReport)
def regression_compare(
    req: RegressionRequest,
    metrics: Annotated[MetricsRegistry, Depends(get_metrics)],
) -> RegressionReport:
    base_report = analyze_frames(req.baseline_frames, build_id=req.baseline_build_id)
    cand_report = analyze_frames(req.candidate_frames, build_id=req.candidate_build_id)
    result = compare_builds(base_report, cand_report, thresholds=req.thresholds)
    metrics.record_frames(base_report.frame_count + cand_report.frame_count)
    metrics.record_regression_result(result.gate)
    return result


@router.post("/uefn/audit", response_model=UefnAuditReport)
def uefn_audit(req: UefnAuditRequest) -> UefnAuditReport:
    try:
        return audit_uefn_island(req)
    except UefnManifestError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/rubric/grade", response_model=RubricGradeReport)
def rubric_grade(
    req: RubricGradeRequest,
    metrics: Annotated[MetricsRegistry, Depends(get_metrics)],
) -> RubricGradeReport:
    try:
        report = grade_submission(req.code, req.language, filename=req.filename)
    except RubricInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    metrics.record_rubric_scan()
    return report


@router.get("/rubric/rules", response_model=list[RubricRule])
def rubric_rules(language: Annotated[RubricLanguage | None, Query()] = None) -> list[RubricRule]:
    return get_rules_by_language(language)
