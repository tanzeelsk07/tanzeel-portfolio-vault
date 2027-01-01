"""Strict Pydantic v2 schemas for support triage, SLA, refunds, attribution, A/B testing, and unit economics."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TicketIntent(StrEnum):
    DELIVERY_DELAY = "DELIVERY_DELAY"
    WRONG_OR_DAMAGED_ITEM = "WRONG_OR_DAMAGED_ITEM"
    REFUND_PENDING = "REFUND_PENDING"
    FRAUD_OR_CHARGEBACK = "FRAUD_OR_CHARGEBACK"
    WARRANTY_CLAIM = "WARRANTY_CLAIM"
    ACCOUNT_OR_PAYMENT = "ACCOUNT_OR_PAYMENT"


class UrgencyLevel(StrEnum):
    P1_CRITICAL = "P1_CRITICAL"
    P2_HIGH = "P2_HIGH"
    P3_MEDIUM = "P3_MEDIUM"
    P4_LOW = "P4_LOW"


class AttributionModel(StrEnum):
    FIRST_TOUCH = "first_touch"
    LAST_TOUCH = "last_touch"
    LINEAR = "linear"
    TIME_DECAY = "time_decay"
    POSITION_BASED = "position_based"


class TriageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: str = "t-1"
    subject: str = ""
    body: str = Field(min_length=1)
    customer_tier: str = "standard"  # "vip" | "plus" | "standard"
    order_value_inr: float = Field(default=0.0, ge=0.0)


class TriageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: str
    intent: TicketIntent
    confidence: float
    urgency: UrgencyLevel
    queue: str
    matched_signals: list[str]
    secondary_intent: TicketIntent | None = None


class SlaTicketInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: str
    customer_tier: str = "standard"
    intent: TicketIntent = TicketIntent.DELIVERY_DELAY
    age_hours: float = Field(ge=0.0)
    backlog_load_ratio: float = Field(default=0.7, ge=0.0, le=3.0)
    order_value_inr: float = Field(default=1000.0, ge=0.0)
    historical_risk: float = Field(default=0.2, ge=0.0, le=1.0)


class SlaPrediction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: str
    sla_target_hours: float
    age_hours: float
    breach_probability: float
    will_breach: bool
    escalate: bool
    reason_codes: list[str]


class RefundCaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = "rf-1"
    reason: str  # "defective" | "counterfeit" | "delayed" | "change_of_mind"
    days_since_delivery: int = Field(ge=0)
    days_since_refund_request: int = Field(ge=0)
    cancellation_fee_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    merchant_refused_refund: bool = False
    grievance_ack_hours: float | None = Field(default=None, ge=0.0)
    grievance_resolution_days: int | None = Field(default=None, ge=0)
    checkout_text: str = ""


class RefundCaseResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    eligible_for_refund: bool
    sla_compliant: bool
    violations: list[str]
    dark_pattern_flags: list[str]
    recommended_action: str


class CopyAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    copy_id: str = "cp-1"
    text: str = Field(min_length=1)


class CopyViolation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str
    severity: str
    span: str
    message: str


class CopyAuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    copy_id: str
    compliant: bool
    block_count: int
    warn_count: int
    violations: list[CopyViolation]


class TouchpointInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    channel: str
    days_before_conversion: float = Field(ge=0.0)


class JourneyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    journey_id: str
    conversion_revenue_inr: float = Field(ge=0.0)
    touchpoints: list[TouchpointInput] = Field(min_length=1)


class AttributionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: AttributionModel = AttributionModel.POSITION_BASED
    half_life_days: float = Field(default=7.0, gt=0.1)
    journeys: list[JourneyInput] = Field(min_length=1)


class AttributionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: AttributionModel
    total_revenue_inr: float
    attributed_sum_inr: float
    conservation_error: float
    by_channel: dict[str, float]


class AbTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experiment_id: str = "exp-1"
    control_visitors: int = Field(gt=0)
    control_conversions: int = Field(ge=0)
    treatment_visitors: int = Field(gt=0)
    treatment_conversions: int = Field(ge=0)
    expected_traffic_ratio: float = Field(default=0.5, gt=0.0, lt=1.0)
    control_values: list[float] | None = None
    treatment_values: list[float] | None = None


class AbTestResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experiment_id: str
    control_rate: float
    treatment_rate: float
    relative_lift: float
    z_stat: float
    p_value: float
    ci_95_low: float
    ci_95_high: float
    significant_alpha_05: bool
    srm_chi2: float
    srm_p_value: float
    srm_detected: bool
    bayes_prob_treatment_wins: float
    bayes_expected_loss_treatment: float
    welch_t_stat: float | None = None
    welch_p_value: float | None = None


class UnitEconomicsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gross_revenue_inr: float = Field(ge=0.0)
    refunds_inr: float = Field(default=0.0, ge=0.0)
    cogs_inr: float = Field(default=0.0, ge=0.0)
    shipping_inr: float = Field(default=0.0, ge=0.0)
    payment_fee_inr: float = Field(default=0.0, ge=0.0)
    marketing_spend_inr: float = Field(default=0.0, ge=0.0)
    new_customers: int = Field(default=1, ge=1)
    repeat_multiplier: float = Field(default=2.2, ge=1.0)


class UnitEconomicsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    net_revenue_inr: float
    cm1_inr: float
    cm2_inr: float
    cm3_inr: float
    cm3_margin_pct: float
    cac_inr: float
    estimated_ltv_inr: float
    ltv_cac_ratio: float


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
    version: str
    checks: dict[str, Any]
