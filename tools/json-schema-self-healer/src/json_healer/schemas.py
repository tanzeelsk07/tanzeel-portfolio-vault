"""Strict Pydantic v2 schemas for healing requests, traces, RFC 6902 patches, and coding-AI evals."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class HealingPolicy(StrEnum):
    STRICT = "strict"
    PERMISSIVE = "permissive"


class RepairStepSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    step: int
    stage: str
    kind: str
    path: str = "$"
    message: str
    confidence: float = Field(ge=0.0, le=1.0)


class JsonPatchOpSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    op: str
    path: str
    value: Any = None


class UnrecoverableDiagnosticSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str
    severity: str = "ERROR"
    line: int = 1
    column: int = 1
    message: str
    recoverable: bool = False


class HealRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    raw: str = Field(max_length=2_000_000)
    json_schema: dict[str, Any] | None = Field(default=None, alias="schema")
    policy: HealingPolicy = HealingPolicy.STRICT
    include_diff: bool = True
    include_patch: bool = True


class HealResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ok: bool
    status: str  # "valid" | "repaired" | "unrecoverable" | "schema_invalid"
    policy: HealingPolicy
    confidence: float = Field(ge=0.0, le=1.0)
    repairs: list[str]
    trace: list[RepairStepSchema] = Field(default_factory=list)
    parse_error: str | None = None
    diagnostics: list[UnrecoverableDiagnosticSchema] = Field(default_factory=list)
    schema_errors: list[str] = Field(default_factory=list)
    parsed: Any = None
    repaired_text: str = ""
    diff: str = ""
    patch: list[dict[str, Any]] = Field(default_factory=list)
    processing_ms: float = 0.0


class BatchHealRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    payloads: list[str] = Field(min_length=1, max_length=5000)
    json_schema: dict[str, Any] | None = Field(default=None, alias="schema")
    policy: HealingPolicy = HealingPolicy.STRICT


class BatchHealResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    valid: int
    repaired: int
    unrecoverable: int
    schema_invalid: int
    avg_confidence: float
    results: list[HealResponse]


class ValidateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    data: Any
    json_schema: dict[str, Any] = Field(alias="schema")


class ValidateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    valid: bool
    errors: list[str]


class CodingEvalSampleSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sample_id: str
    preset: str = "defect_report"
    taxonomy: str = "unknown"
    candidates: list[str] = Field(min_length=1, max_length=20)
    policy: HealingPolicy = HealingPolicy.STRICT


class CodingEvalBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    samples: list[CodingEvalSampleSchema] = Field(min_length=1, max_length=2000)
    k_values: list[int] = Field(default_factory=lambda: [1, 3])


class CodingEvalSampleResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sample_id: str
    preset: str
    taxonomy: str
    n_candidates: int
    n_valid: int
    raw_valid_count: int
    best_confidence: float
    pass_at_k: dict[str, float]


class CodingEvalBatchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_samples: int
    overall_pass_at_k: dict[str, float]
    raw_pass_at_k: dict[str, float]
    taxonomy_breakdown: dict[str, dict[str, float]]
    results: list[CodingEvalSampleResult]


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
    version: str
    checks: dict[str, Any]
