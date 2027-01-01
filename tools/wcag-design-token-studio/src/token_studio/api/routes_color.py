"""Color science endpoints: WCAG 2.1 + APCA audit, OKLCH remediation, and CVD audit."""

from __future__ import annotations

from fastapi import APIRouter

from ..color_science import audit_cvd_palette, audit_palette_full, remediate_oklch
from ..metrics import METRICS
from ..schemas import (
    CvdAuditRequest,
    CvdAuditResponse,
    PaletteAuditRequest,
    PaletteAuditResponse,
    RemediationRequest,
    RemediationResult,
)

router = APIRouter(prefix="/v1", tags=["color-science"])


@router.post("/audit", response_model=PaletteAuditResponse)
def audit_palette_endpoint(req: PaletteAuditRequest) -> PaletteAuditResponse:
    return audit_palette_full(req.tokens, min_ratio=req.min_ratio)


@router.post("/remediate", response_model=RemediationResult)
def remediate_endpoint(req: RemediationRequest) -> RemediationResult:
    result = remediate_oklch(
        req.fg_hex,
        req.bg_hex,
        target_wcag=req.target_wcag,
        target_apca=req.target_apca,
        lock_chroma=req.lock_chroma,
    )
    METRICS.record_remediation(achieved=result.achieved)
    return result


@router.post("/cvd/audit", response_model=CvdAuditResponse)
def cvd_audit_endpoint(req: CvdAuditRequest) -> CvdAuditResponse:
    return audit_cvd_palette(req.tokens, min_delta_e=req.min_delta_e)
