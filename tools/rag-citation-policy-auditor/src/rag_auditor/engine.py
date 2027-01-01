"""Backward-compatible facade delegating exclusively to the unified v3 grounding pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .grounding.scorers import cosine_similarity as cosine
from .grounding.verifier import verify_claims
from .multilingual.splitter import split_claims
from .reports.renderer import render_markdown as format_markdown


@dataclass(frozen=True)
class ClaimVerdict:
    index: int
    claim: str
    verdict: str
    lexical_overlap: float
    cosine_similarity: float
    evidence_clause: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def split_sentences(text: str) -> list[str]:
    """Split text into sentence strings using the multilingual legal-abbreviation-safe splitter."""
    return [span.text for span in split_claims(text, min_chars=8)]


def audit_document(source_text: str, answer_text: str, overlap_threshold: float = 0.45) -> dict[str, Any]:
    """Legacy dictionary contract for sentence-level RAG grounding verification."""
    claims = verify_claims(source_text, answer_text, overlap_threshold=overlap_threshold)
    verdicts = [
        ClaimVerdict(
            index=c.index,
            claim=c.claim,
            verdict=c.verdict.value,
            lexical_overlap=c.lexical_overlap,
            cosine_similarity=c.cosine_similarity,
            evidence_clause=c.evidence_clause,
            reason=c.reason,
        )
        for c in claims
    ]
    supported = sum(1 for v in verdicts if v.verdict == "SUPPORTED")
    return {
        "summary": {
            "total_claims": len(verdicts),
            "supported": supported,
            "flagged": len(verdicts) - supported,
            "grounded_pct": round((supported / max(1, len(verdicts))) * 100.0, 1),
        },
        "claims": [v.to_dict() for v in verdicts],
    }


def audit_answer(source_text: str, answer_text: str) -> dict[str, Any]:
    """Legacy CLI wrapper contract returning ``overlap`` key per claim."""
    base = audit_document(source_text, answer_text, overlap_threshold=0.45)
    claims_out: list[dict[str, Any]] = []
    for c in base["claims"]:
        claims_out.append({
            "index": c["index"],
            "claim": c["claim"],
            "verdict": c["verdict"],
            "overlap": c["lexical_overlap"],
            "evidence_clause": c["evidence_clause"],
            "reason": c["reason"],
        })
    return {"summary": base["summary"], "claims": claims_out}


__all__ = ["ClaimVerdict", "audit_answer", "audit_document", "cosine", "format_markdown", "split_sentences"]
