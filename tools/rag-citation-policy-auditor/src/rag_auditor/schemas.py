"""Strict Pydantic v2 schemas for RAG claim audits, citations, policies, storage, and API."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LanguageCode(StrEnum):
    EN = "en"
    HI = "hi"
    MR = "mr"
    HINGLISH = "hinglish"


class SeverityTier(StrEnum):
    BLOCK = "BLOCK"
    WARN = "WARN"
    INFO = "INFO"


class ClaimVerdictCode(StrEnum):
    SUPPORTED = "SUPPORTED"
    WEAK = "WEAK"
    NUMERIC_MISMATCH = "NUMERIC_MISMATCH"
    CURRENCY_MISMATCH = "CURRENCY_MISMATCH"
    DATE_MISMATCH = "DATE_MISMATCH"
    EXCEPTION_MISSING = "EXCEPTION_MISSING"
    CONTRADICTION = "CONTRADICTION"
    FABRICATED_CITATION = "FABRICATED_CITATION"
    POLICY_BLOCK = "POLICY_BLOCK"
    UNSUPPORTED = "UNSUPPORTED"


class CitationSpan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    raw: str
    kind: str  # "numeric_bracket" | "doc_ref" | "clause_ref" | "section_ref" | "article_ref"
    normalized: str
    start: int
    end: int
    grounded: bool = True


class PolicyViolation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_id: str
    pack_id: str
    title: str
    severity: SeverityTier
    category: str
    matched_text: str
    start: int = 0
    end: int = 0
    message: str
    remediation: str = ""
    claim_index: int | None = None


class PolicyRuleDef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str
    title: str
    severity: SeverityTier
    category: str
    description: str
    languages: list[str] = Field(default_factory=lambda: ["en", "hi", "mr", "hinglish"])
    predicate: str  # "regex" | "contains_any" | "missing_disclaimer" | "pii_leak" | "uncited_high_stakes"
    patterns: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    disclaimer_keywords: list[str] = Field(default_factory=list)
    require_citation: bool = False
    target: str = "answer"  # "answer" | "claim" | "source_vs_answer"
    remediation: str = ""


class PolicyPackDef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pack_id: str
    name: str
    version: str = "1.0.0"
    jurisdiction: str = "IN / Global"
    description: str
    rules: list[PolicyRuleDef] = Field(min_length=1)


class ClaimAuditResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    index: int
    claim: str
    start: int
    end: int
    verdict: ClaimVerdictCode
    language: LanguageCode
    lexical_overlap: float = Field(ge=0.0, le=1.0)
    cosine_similarity: float = Field(ge=0.0, le=1.0)
    bm25_score: float = Field(ge=0.0)
    ngram_overlap: float = Field(ge=0.0, le=1.0)
    embed_similarity: float = Field(ge=0.0, le=1.0)
    combined_score: float = Field(ge=0.0, le=1.0)
    evidence_clause: str
    evidence_index: int | None = None
    citations: list[CitationSpan] = Field(default_factory=list)
    fabricated_citations: list[str] = Field(default_factory=list)
    unmatched_numbers: list[str] = Field(default_factory=list)
    unmatched_currencies: list[str] = Field(default_factory=list)
    unmatched_dates: list[str] = Field(default_factory=list)
    policy_violations: list[PolicyViolation] = Field(default_factory=list)
    reason: str


class AuditSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_claims: int
    supported: int
    weak: int
    flagged: int
    blocked: int
    grounded_pct: float
    policy_blocks: int
    policy_warnings: int
    policy_infos: int
    fabricated_citations: int
    compliance_status: str  # "PASS" | "WARN" | "BLOCK"


class AuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_text: str = Field(min_length=1, max_length=250_000)
    answer_text: str = Field(min_length=1, max_length=250_000)
    policy_packs: list[str] = Field(default_factory=lambda: ["enterprise_ai_grounding"])
    language: LanguageCode | None = None
    overlap_threshold: float = Field(default=0.45, ge=0.0, le=1.0)
    known_doc_ids: list[str] = Field(default_factory=list)
    persist: bool = True
    document_ref: str = ""


class AuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audit_id: str
    created_at: str
    language: LanguageCode
    detected_source_language: LanguageCode
    policy_packs: list[str]
    document_ref: str = ""
    summary: AuditSummary
    claims: list[ClaimAuditResult]
    policy_violations: list[PolicyViolation]
    entities_detected: dict[str, list[str]] = Field(default_factory=dict)
    processing_ms: float = 0.0


class BatchAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[AuditRequest] = Field(min_length=1, max_length=500)


class BatchAuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    passed: int
    warned: int
    blocked: int
    avg_grounded_pct: float
    results: list[AuditResponse]


class PolicyValidateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pack: dict[str, Any]


class AuditHistoryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audit_id: str
    created_at: str
    language: str
    document_ref: str
    total_claims: int
    supported: int
    flagged: int
    grounded_pct: float
    policy_blocks: int
    policy_warnings: int
    compliance_status: str


class ComplianceTrendPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day: str
    language: str
    runs: int
    avg_grounded_pct: float
    total_blocks: int
    total_warnings: int


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
    version: str
    checks: dict[str, Any]
