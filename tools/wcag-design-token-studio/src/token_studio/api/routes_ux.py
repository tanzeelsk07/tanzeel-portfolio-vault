"""UX accessibility validator endpoints (focus rings, touch targets, typography, motion safety)."""

from __future__ import annotations

from fastapi import APIRouter

from ..schemas import UxAuditRequest, UxAuditResponse
from ..validators import audit_ux_components

router = APIRouter(prefix="/v1", tags=["ux-validators"])


@router.post("/ux/audit", response_model=UxAuditResponse)
def ux_audit_endpoint(req: UxAuditRequest) -> UxAuditResponse:
    return audit_ux_components(req)
