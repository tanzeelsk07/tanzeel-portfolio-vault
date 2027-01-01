"""End-to-end multilingual RAG grounding & legal policy audit pipeline."""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from .config import get_settings
from .grounding import DenseEmbedder, extract_entities, verify_claims
from .metrics import METRICS
from .multilingual import detect_language, normalize_unicode, split_claims
from .policies import PolicyEngine
from .schemas import (
    AuditRequest,
    AuditResponse,
    AuditSummary,
    ClaimVerdictCode,
    SeverityTier,
)
from .storage import AuditStore


def run_audit(
    request: AuditRequest,
    *,
    policy_engine: PolicyEngine | None = None,
    store: AuditStore | None = None,
    embedder: DenseEmbedder | None = None,
    record_metrics: bool = True,
) -> AuditResponse:
    """Execute full multilingual grounding, citation, entity, and policy evaluation."""
    t0 = time.perf_counter()
    cfg = get_settings()
    engine = policy_engine or PolicyEngine(cfg.policies_dir)

    src_norm = normalize_unicode(request.source_text)
    ans_norm = normalize_unicode(request.answer_text)
    src_lang = detect_language(src_norm)
    ans_lang = request.language or detect_language(ans_norm)

    claim_spans = split_claims(ans_norm, min_chars=8)
    violations, by_claim = engine.evaluate(
        ans_norm,
        claim_spans,
        request.policy_packs,
        language=ans_lang.value,
    )

    claims = verify_claims(
        src_norm,
        ans_norm,
        overlap_threshold=request.overlap_threshold,
        known_doc_ids=request.known_doc_ids,
        claim_violations_map=by_claim,
        embedder=embedder,
        answer_language=ans_lang,
    )

    supported = sum(1 for c in claims if c.verdict == ClaimVerdictCode.SUPPORTED)
    weak = sum(1 for c in claims if c.verdict == ClaimVerdictCode.WEAK)
    blocked_claims = sum(1 for c in claims if c.verdict == ClaimVerdictCode.POLICY_BLOCK)
    fabricated = sum(len(c.fabricated_citations) for c in claims)
    policy_blocks = sum(1 for v in violations if v.severity == SeverityTier.BLOCK)
    policy_warnings = sum(1 for v in violations if v.severity == SeverityTier.WARN)
    policy_infos = sum(1 for v in violations if v.severity == SeverityTier.INFO)
    total = len(claims)
    flagged = total - supported
    grounded_pct = round((supported / max(1, total)) * 100.0, 1)

    if policy_blocks > 0 or fabricated > 0 or any(c.verdict == ClaimVerdictCode.CONTRADICTION for c in claims):
        status = "BLOCK"
    elif flagged > 0 or policy_warnings > 0:
        status = "WARN"
    else:
        status = "PASS"

    entities = extract_entities(ans_norm).to_summary_dict()
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    response = AuditResponse(
        audit_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
        created_at=datetime.now(UTC).isoformat(),
        language=ans_lang,
        detected_source_language=src_lang,
        policy_packs=list(request.policy_packs),
        document_ref=request.document_ref,
        summary=AuditSummary(
            total_claims=total,
            supported=supported,
            weak=weak,
            flagged=flagged,
            blocked=blocked_claims,
            grounded_pct=grounded_pct,
            policy_blocks=policy_blocks,
            policy_warnings=policy_warnings,
            policy_infos=policy_infos,
            fabricated_citations=fabricated,
            compliance_status=status,
        ),
        claims=claims,
        policy_violations=violations,
        entities_detected=entities,
        processing_ms=elapsed_ms,
    )

    if request.persist and store is not None:
        store.save_audit(response)

    if record_metrics:
        METRICS.record_audit(
            language=ans_lang.value,
            outcome=status,
            verdicts=[c.verdict.value for c in claims],
            violations=[(v.pack_id, v.severity.value) for v in violations],
        )

    return response


def default_policy_engine(policies_dir: Path | None = None) -> PolicyEngine:
    cfg = get_settings()
    return PolicyEngine(policies_dir or cfg.policies_dir)
