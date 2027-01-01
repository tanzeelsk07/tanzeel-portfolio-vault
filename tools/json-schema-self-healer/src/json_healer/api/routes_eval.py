"""Coding-AI tool-call evaluation endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from ..coding_eval import evaluate_coding_batch
from ..schemas import CodingEvalBatchRequest, CodingEvalBatchResponse

router = APIRouter(prefix="/v1/eval", tags=["coding-eval"])


@router.post("/coding", response_model=CodingEvalBatchResponse, summary="Score LLM tool-call candidates (pass@k & taxonomy)")
def eval_coding_batch(req: CodingEvalBatchRequest) -> CodingEvalBatchResponse:
    return evaluate_coding_batch(req)
