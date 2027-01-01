"""Single, batch, and HTML/JSON export audit endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse, Response

from ..pipeline import run_audit
from ..policies import PolicyEngine
from ..reports import render_html, render_markdown
from ..schemas import AuditRequest, AuditResponse, BatchAuditRequest, BatchAuditResponse
from ..storage import AuditStore
from .dependencies import get_audit_store, get_policy_engine

router = APIRouter(prefix="/v1", tags=["audits"])


@router.post("/audit", response_model=AuditResponse, summary="Audit one RAG answer against source text and policy packs")
def audit_single(
    req: AuditRequest,
    engine: PolicyEngine = Depends(get_policy_engine),
    store: AuditStore = Depends(get_audit_store),
) -> AuditResponse:
    return run_audit(req, policy_engine=engine, store=store)


@router.post("/audit/batch", response_model=BatchAuditResponse, summary="Audit up to 500 RAG responses in one batch")
def audit_batch(
    req: BatchAuditRequest,
    engine: PolicyEngine = Depends(get_policy_engine),
    store: AuditStore = Depends(get_audit_store),
) -> BatchAuditResponse:
    results = [run_audit(item, policy_engine=engine, store=store) for item in req.items]
    total = len(results)
    passed = sum(1 for r in results if r.summary.compliance_status == "PASS")
    warned = sum(1 for r in results if r.summary.compliance_status == "WARN")
    blocked = sum(1 for r in results if r.summary.compliance_status == "BLOCK")
    avg_grounded = round(sum(r.summary.grounded_pct for r in results) / max(1, total), 2)
    return BatchAuditResponse(
        total=total,
        passed=passed,
        warned=warned,
        blocked=blocked,
        avg_grounded_pct=avg_grounded,
        results=results,
    )


@router.get("/audits/{audit_id}", response_model=AuditResponse, summary="Fetch a persisted audit run by ID")
def get_audit_by_id(
    audit_id: str,
    store: AuditStore = Depends(get_audit_store),
) -> AuditResponse:
    return store.get_audit(audit_id)


@router.get("/audits/{audit_id}/report", summary="Download a persisted audit as JSON, Markdown, or HTML")
def export_audit_report(
    audit_id: str,
    fmt: str = Query(default="html", pattern="^(html|md|json)$"),
    store: AuditStore = Depends(get_audit_store),
) -> Response:
    audit = store.get_audit(audit_id)
    payload = audit.model_dump()
    if fmt == "html":
        return HTMLResponse(content=render_html(payload))
    if fmt == "md":
        return Response(content=render_markdown(payload), media_type="text/markdown; charset=utf-8")
    return Response(content=audit.model_dump_json(indent=2), media_type="application/json")
