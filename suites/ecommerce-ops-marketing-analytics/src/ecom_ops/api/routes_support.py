"""Support ops endpoints: ticket triage, SLA breach prediction, and Consumer Rights refund check."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..config import Settings
from ..metrics import METRICS
from ..schemas import (
    RefundCaseRequest,
    RefundCaseResponse,
    SlaPrediction,
    SlaTicketInput,
    TriageRequest,
    TriageResponse,
)
from ..support import classify_ticket, evaluate_refund_case, load_policy_yaml, predict_sla_breach
from ..warehouse import OpsWarehouse
from .dependencies import get_app_settings, get_warehouse

router = APIRouter(prefix="/v1", tags=["support-and-compliance"])


@router.post("/support/triage", response_model=TriageResponse)
def triage_endpoint(req: TriageRequest) -> TriageResponse:
    res = classify_ticket(req)
    METRICS.record_ticket(res.intent.value)
    return res


@router.post("/support/sla", response_model=SlaPrediction)
def sla_endpoint(
    req: SlaTicketInput,
    wh: OpsWarehouse = Depends(get_warehouse),
) -> SlaPrediction:
    pred = predict_sla_breach(req)
    wh.save_sla_prediction(pred, customer_id="api", tier=req.customer_tier, intent=req.intent.value, order_value_inr=req.order_value_inr)
    return pred


@router.post("/support/refund-check", response_model=RefundCaseResponse)
def refund_endpoint(
    req: RefundCaseRequest,
    settings: Settings = Depends(get_app_settings),
    wh: OpsWarehouse = Depends(get_warehouse),
) -> RefundCaseResponse:
    res = evaluate_refund_case(req, settings.policies_dir)
    wh.save_refund_case(res, reason=req.reason, days_since_request=req.days_since_refund_request)
    return res


@router.get("/policies")
def list_policies(settings: Settings = Depends(get_app_settings)) -> dict[str, Any]:
    consumer = load_policy_yaml(settings.policies_dir, "indian_consumer_ecommerce_rules")
    marketing = load_policy_yaml(settings.policies_dir, "marketing_copy_compliance")
    return {
        "policies": [
            {"name": consumer.get("name"), "version": consumer.get("version"), "jurisdiction": consumer.get("jurisdiction")},
            {"name": marketing.get("name"), "version": marketing.get("version"), "description": marketing.get("description")},
        ]
    }
