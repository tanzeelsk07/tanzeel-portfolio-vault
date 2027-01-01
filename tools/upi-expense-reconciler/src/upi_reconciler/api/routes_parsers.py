"""Parser catalog and institution auto-detection endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from ..parsers import detect_institution, list_parsers
from ..schemas import ParserDetectRequest, ParserDetectResponse, ParserInfoSchema

router = APIRouter(prefix="/v1/parsers", tags=["Parsers"])


@router.get("", response_model=list[ParserInfoSchema], summary="List supported Indian bank & UPI parsers")
def get_parsers() -> list[ParserInfoSchema]:
    return list_parsers()


@router.post("/detect", response_model=ParserDetectResponse, summary="Auto-detect institution schema from CSV/TSV/JSON headers")
def detect(req: ParserDetectRequest) -> ParserDetectResponse:
    inst, kind, conf, matched = detect_institution(req.headers)
    return ParserDetectResponse(
        detected_institution=inst,
        kind=kind,
        confidence=conf,
        matched_headers=matched,
    )
