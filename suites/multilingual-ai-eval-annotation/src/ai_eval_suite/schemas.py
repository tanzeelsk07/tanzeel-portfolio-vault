"""Strict Pydantic v2 schemas for RLHF ratings, IAA, leaderboard, coding grader, multilingual NLP, and pipelines."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LanguageTag(StrEnum):
    EN = "en"
    HI = "hi"
    MR = "mr"
    HINGLISH = "hinglish"
    MR_EN = "mr_en"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class PairwiseOutcome(StrEnum):
    A = "a"
    B = "b"
    TIE = "tie"


class RubricScoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=1)
    annotator_id: str = Field(min_length=1)
    rubric_name: str = "rlhf_multilingual_general"
    scores: dict[str, int] = Field(min_length=1)
    language: str = "en"
    dwell_time_s: float = Field(default=30.0, ge=0.0)
    notes: str = ""


class RubricScoreResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    annotator_id: str
    rubric_name: str
    weighted_score: float
    normalized_score: float
    passed_safety_gates: bool
    triggered_gates: list[str]
    speeding_alert: bool


class PairwiseVoteInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=1)
    annotator_id: str = Field(min_length=1)
    model_a: str = Field(min_length=1)
    model_b: str = Field(min_length=1)
    outcome: PairwiseOutcome
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    language: str = "en"
    dwell_time_s: float = Field(default=25.0, ge=0.0)


class LeaderboardEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    elo: float
    bt_score: float
    bt_ci_low: float
    bt_ci_high: float
    matches: int
    wins: float
    win_rate: float


class LeaderboardResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_votes: int
    models: list[LeaderboardEntry]


class IaaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Matrix of shape [num_items][num_raters]; None indicates missing rating.
    ratings_matrix: list[list[int | str | None]] = Field(min_length=2)
    metric_mode: str = "nominal"  # "nominal" | "ordinal"
    categories: list[int | str] | None = None


class IaaResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: int
    raters: int
    cohens_kappa_pairwise_mean: float | None
    fleiss_kappa: float | None
    krippendorff_alpha: float | None
    metric_mode: str
    interpretation: str


class AdjudicationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    votes: dict[str, str] = Field(min_length=1)
    annotator_weights: dict[str, float] = Field(default_factory=dict)
    golden_label: str | None = None
    min_consensus_ratio: float = Field(default=0.6, ge=0.34, le=1.0)


class AdjudicationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    decision: str
    method: str
    confidence: float
    escalate: bool
    vote_counts: dict[str, int]
    matches_golden: bool | None = None


class CodeFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule: str
    severity: str  # "CRITICAL" | "HIGH" | "MEDIUM" | "LOW"
    line: int
    message: str
    hint: str


class CodeGradeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    submission_id: str = "sub-1"
    language: str = "python"  # "python" | "sql" | "javascript" | "cpp"
    code: str = Field(min_length=1)
    test_code: str | None = None
    timeout_s: float = Field(default=2.0, gt=0.1, le=5.0)
    run_sandbox: bool = False


class CodeGradeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    submission_id: str
    language: str
    passed: bool
    score: float
    cyclomatic_complexity: int
    syntax_valid: bool
    sandbox_executed: bool
    sandbox_exit_code: int | None
    sandbox_stdout: str
    sandbox_stderr: str
    timed_out: bool
    findings: list[CodeFinding]
    hallucinated_apis: list[dict[str, str]]


class MultilingualAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_text: str = Field(min_length=1)
    target_text: str | None = None
    expected_language: str | None = None


class ScriptProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    normalized_text: str
    detected_language: LanguageTag
    latin_alpha_count: int
    devanagari_alpha_count: int
    latin_ratio: float
    devanagari_ratio: float
    cmi_score: float
    zero_width_removed: int
    digits_folded: int
    est_tokens_per_100_chars: float


class MultilingualAuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: ScriptProfile
    target: ScriptProfile | None = None
    parity_score: float | None = None
    number_match: bool | None = None
    transliteration_warnings: list[str]
    parity_notes: list[str]


class TokenBudgetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cases: int = Field(ge=1)
    in_tokens: int = Field(ge=0)
    out_tokens: int = Field(ge=0)
    price_in_per_million: float = Field(ge=0.0)
    price_out_per_million: float = Field(ge=0.0)
    cache_hit_rate: float = Field(default=0.0, ge=0.0, le=1.0)


class TokenBudgetResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    billable_in_tokens: int
    billable_out_tokens: int
    estimated_cost_usd: float
    cost_per_task_usd: float


class GuardrailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str


class GuardrailResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    safe: bool
    flags: list[str]


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
    version: str
    checks: dict[str, Any]
