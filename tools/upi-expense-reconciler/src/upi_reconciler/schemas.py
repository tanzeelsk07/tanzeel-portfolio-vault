"""Pydantic v2 contracts shared across parsers, reconciliation engine, SDK, and FastAPI."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class InstitutionCode(StrEnum):
    GENERIC_UPI = "generic_upi"
    GENERIC_BANK = "generic_bank"
    HDFC = "hdfc"
    SBI = "sbi"
    ICICI = "icici"
    AXIS = "axis"
    KOTAK = "kotak"
    PHONEPE = "phonepe"
    GPAY = "gpay"
    PAYTM = "paytm"


class Severity(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TxType(StrEnum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"
    REFUND = "REFUND"
    CHARGEBACK = "CHARGEBACK"
    REVERSAL = "REVERSAL"


class ReconciliationConfigSchema(BaseModel):
    """Tunable parameters for the 6-stage reconciliation pipeline."""

    model_config = ConfigDict(extra="forbid")

    duplicate_window_minutes: int = Field(default=30, ge=1, le=1440)
    fuzzy_window_minutes: int = Field(default=120, ge=1, le=10080)
    rounding_tolerance_inr: float = Field(default=0.05, ge=0.0, le=5.0)
    high_value_threshold_inr: float = Field(default=10_000.0, ge=100.0)
    settlement_sla_hours: float = Field(default=48.0, ge=1.0, le=720.0)
    merchant_similarity_threshold: float = Field(default=0.62, ge=0.1, le=1.0)
    split_max_legs: int = Field(default=4, ge=2, le=6)
    enable_split_matching: bool = Field(default=True)
    enable_fuzzy_matching: bool = Field(default=True)


class NormalizedUpiRecord(BaseModel):
    """Canonical UPI/wallet transaction normalized from any supported institution."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tx_id: str
    ref_id: str
    tx_date: datetime
    merchant: str
    vpa: str = ""
    category: str = "Uncategorized"
    tx_type: str = "DEBIT"
    status: str = "COMPLETED"
    amount: float
    institution: str = "generic_upi"
    currency: str = "INR"
    row_number: int = 0


class NormalizedBankRecord(BaseModel):
    """Canonical bank settlement statement record."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    bank_id: str
    ref_id: str
    tx_date: datetime
    status: str = "SETTLED"
    amount: float
    institution: str = "generic_bank"
    narration: str = ""
    merchant_hint: str = ""
    currency: str = "INR"
    row_number: int = 0


class QuarantineRow(BaseModel):
    """Malformed or incomplete row quarantined during ingestion instead of crashing."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    row_number: int
    institution: str
    reason: str
    raw_snippet: str


class FindingSchema(BaseModel):
    """Explainable reconciliation anomaly with risk score and remediation guidance."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    finding_id: str = ""
    code: str
    severity: Severity
    stage: str = "reconcile"
    tx_id: str
    ref_id: str
    detail: str
    risk_score: int = Field(default=0, ge=0, le=100)
    reason_codes: list[str] = Field(default_factory=list)
    recommended_action: str = ""
    amount_delta: float = 0.0
    matched_ids: list[str] = Field(default_factory=list)


class MatchLinkSchema(BaseModel):
    """Audit link proving how a UPI transaction reconciled against bank settlement(s)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    match_type: str
    confidence: float = Field(ge=0.0, le=1.0)
    upi_tx_ids: list[str]
    bank_ids: list[str]
    ref_ids: list[str]
    amount_upi: float
    amount_bank: float
    settlement_lag_hours: float | None = None
    note: str = ""


class ColumnQualityStat(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    column: str
    null_count: int
    null_rate: float
    unique_count: int


class OutlierRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    tx_id: str
    ref_id: str
    amount: float
    z_score: float
    method: str


class QualityScorecardSchema(BaseModel):
    """Automated data-quality scorecard produced before/during reconciliation."""

    model_config = ConfigDict(extra="forbid")

    institution: str
    total_rows: int
    valid_rows: int
    quarantined_rows: int
    expected_columns: list[str]
    observed_columns: list[str]
    missing_columns: list[str]
    extra_columns: list[str]
    schema_drift_detected: bool
    duplicate_ref_count: int
    duplicate_refs_sample: list[str]
    future_timestamp_count: int
    non_monotonic_timestamp_count: int
    amount_min: float
    amount_median: float
    amount_p95: float
    amount_max: float
    amount_iqr: float
    outlier_count: int
    outliers_sample: list[OutlierRecord]
    merchant_entropy_bits: float
    column_stats: list[ColumnQualityStat]
    score: float = Field(ge=0.0, le=100.0)
    grade: str


class ReconciliationSummarySchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    upi_rows: int
    bank_rows: int
    clean_matches: int
    fuzzy_matches: int = 0
    split_matches: int = 0
    refund_pairs: int = 0
    findings_count: int
    gross_spend: float
    total_refunds: float
    net_spend: float
    match_rate: float = 0.0
    quarantined_upi_rows: int = 0
    quarantined_bank_rows: int = 0
    sla_breach_count: int = 0
    avg_settlement_lag_hours: float | None = None
    p95_settlement_lag_hours: float | None = None
    processing_ms: float = 0.0
    rows_per_sec: float = 0.0


class ReconciliationBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_label: str = Field(default="manual-api-batch", min_length=1, max_length=120)
    upi_rows: list[NormalizedUpiRecord] = Field(min_length=1, max_length=25_000)
    bank_rows: list[NormalizedBankRecord] = Field(default_factory=list, max_length=25_000)
    config: ReconciliationConfigSchema = Field(default_factory=ReconciliationConfigSchema)
    persist: bool = Field(default=True)


class ReconciliationReportSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_id: str
    batch_label: str = ""
    summary: ReconciliationSummarySchema
    monthly_totals: dict[str, float]
    category_totals: dict[str, float]
    anomaly_counts: dict[str, int]
    stage_counts: dict[str, int] = Field(default_factory=dict)
    findings: list[FindingSchema]
    match_links: list[MatchLinkSchema] = Field(default_factory=list)
    quality_upi: QualityScorecardSchema | None = None
    quality_bank: QualityScorecardSchema | None = None


class ParserInfoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    institution: str
    kind: str
    supported_formats: list[str]
    required_aliases: list[str]
    sample_headers: list[str]


class ParserDetectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    headers: list[str] = Field(min_length=1, max_length=120)


class ParserDetectResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detected_institution: str
    kind: str
    confidence: float
    matched_headers: list[str]


class QualityProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institution: str = "generic_upi"
    content: str = Field(min_length=1, max_length=5_000_000)
    file_format: str = Field(default="csv", pattern="^(csv|tsv|json)$")


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
    version: str
    checks: dict[str, Any]


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error_code: str
    message: str
    request_id: str
