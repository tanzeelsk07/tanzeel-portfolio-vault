"""Annotation, RLHF pairwise leaderboard, IAA, adjudication, rubric, and export endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Response

from ..annotation import (
    adjudicate_votes,
    compute_iaa_summary,
    load_rubrics,
    rank_pairwise_votes,
    score_rubric,
)
from ..config import Settings
from ..metrics import METRICS
from ..schemas import (
    AdjudicationRequest,
    AdjudicationResponse,
    IaaRequest,
    IaaResponse,
    LeaderboardResponse,
    PairwiseVoteInput,
    RubricScoreRequest,
    RubricScoreResponse,
)
from ..storage import AnnotationStore
from .dependencies import get_app_settings, get_store

router = APIRouter(prefix="/v1", tags=["annotations-and-rlhf"])


@router.post("/annotations/rating", response_model=RubricScoreResponse)
def submit_rating(
    req: RubricScoreRequest,
    settings: Settings = Depends(get_app_settings),
    store: AnnotationStore = Depends(get_store),
) -> RubricScoreResponse:
    res = score_rubric(req, settings.rubrics_dir)
    store.save_rubric_rating(res, req.scores, language=req.language, dwell_time_s=req.dwell_time_s)
    METRICS.record_annotation("rubric_rating")
    return res


@router.post("/annotations/pairwise", response_model=LeaderboardResponse)
def submit_pairwise(
    vote: PairwiseVoteInput,
    store: AnnotationStore = Depends(get_store),
) -> LeaderboardResponse:
    store.save_pairwise_vote(vote)
    METRICS.record_annotation("pairwise_vote")
    return rank_pairwise_votes(store.list_pairwise_votes())


@router.get("/leaderboard", response_model=LeaderboardResponse)
def get_leaderboard(store: AnnotationStore = Depends(get_store)) -> LeaderboardResponse:
    return rank_pairwise_votes(store.list_pairwise_votes())


@router.get("/annotators/health")
def annotator_health(store: AnnotationStore = Depends(get_store)) -> dict[str, Any]:
    return {"annotators": store.get_annotator_health()}


@router.post("/iaa", response_model=IaaResponse)
def iaa_endpoint(req: IaaRequest) -> IaaResponse:
    return compute_iaa_summary(req.ratings_matrix, metric_mode=req.metric_mode, categories=req.categories)


@router.post("/adjudicate", response_model=AdjudicationResponse)
def adjudicate_endpoint(req: AdjudicationRequest) -> AdjudicationResponse:
    return adjudicate_votes(req)


@router.get("/rubrics")
def list_rubrics(settings: Settings = Depends(get_app_settings)) -> dict[str, Any]:
    loaded = load_rubrics(settings.rubrics_dir)
    return {
        "rubrics": [
            {"name": k, "version": v.get("version", "1.0"), "description": v.get("description", "")}
            for k, v in loaded.items()
        ]
    }


@router.get("/export/{dataset}")
def export_rlhf_dataset(
    dataset: str,
    fmt: str = Query(default="jsonl", pattern="^(jsonl|csv)$"),
    store: AnnotationStore = Depends(get_store),
) -> Response:
    payload = store.export_dataset(dataset, fmt=fmt)
    media = "application/x-ndjson" if fmt == "jsonl" else "text/csv"
    return Response(content=payload, media_type=media)
