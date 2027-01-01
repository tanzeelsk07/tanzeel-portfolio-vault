"""Span-level citation extractor and fabricated-citation detector."""

from __future__ import annotations

import re

from ..multilingual.unicode_norm import normalize_digits
from ..schemas import CitationSpan

_CITATION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("doc_ref", re.compile(r"\[doc:([A-Za-z0-9_.:/-]+)\]", re.IGNORECASE)),
    ("numeric_bracket", re.compile(r"\[(\d{1,3})\]")),
    ("clause_ref", re.compile(r"(?:Clause|Cl\.|खंड|कलम)\s*(\d+(?:\.\d+)*(?:\([A-Za-z0-9]+\))?)", re.IGNORECASE)),
    ("section_ref", re.compile(r"(?:Section|Sec\.|धारा)\s*(\d+(?:\.\d+)*(?:\([A-Za-z0-9]+\))*)", re.IGNORECASE)),
    ("article_ref", re.compile(r"(?:Article|Art\.|अनुच्छेद)\s*(\d+(?:\.\d+)*(?:\([A-Za-z0-9]+\))*)", re.IGNORECASE)),
)


def extract_citations(text: str) -> list[CitationSpan]:
    """Extract structured inline citation spans from Latin and Devanagari text."""
    norm = normalize_digits(text)
    spans: list[CitationSpan] = []
    seen_ranges: set[tuple[int, int]] = set()

    for kind, pattern in _CITATION_PATTERNS:
        for match in pattern.finditer(norm):
            rng = (match.start(), match.end())
            if rng in seen_ranges:
                continue
            seen_ranges.add(rng)
            ident = match.group(1).strip().lower()
            if kind == "clause_ref":
                normalized = f"clause:{ident}"
            elif kind == "section_ref":
                normalized = f"section:{ident}"
            elif kind == "article_ref":
                normalized = f"article:{ident}"
            elif kind == "doc_ref":
                normalized = f"doc:{ident}"
            else:
                normalized = f"ref:{ident}"
            spans.append(
                CitationSpan(
                    raw=match.group(0),
                    kind=kind,
                    normalized=normalized,
                    start=match.start(),
                    end=match.end(),
                    grounded=True,
                )
            )
    spans.sort(key=lambda c: c.start)
    return spans


def verify_citations(
    claim_citations: list[CitationSpan],
    source_text: str,
    *,
    num_source_clauses: int,
    known_doc_ids: list[str] | None = None,
) -> tuple[list[CitationSpan], list[str]]:
    """Verify extracted claim citations against source clauses and optional doc ID registry."""
    if not claim_citations:
        return [], []

    source_cites = {c.normalized for c in extract_citations(source_text)}
    allowed_docs = {f"doc:{d.strip().lower()}" for d in (known_doc_ids or [])}
    verified: list[CitationSpan] = []
    fabricated: list[str] = []

    for cite in claim_citations:
        is_ok = False
        if cite.kind == "numeric_bracket":
            idx = int(cite.normalized.split(":")[1])
            is_ok = 1 <= idx <= max(1, num_source_clauses) or cite.normalized in source_cites
        elif cite.kind == "doc_ref":
            doc_id = cite.normalized.split(":", 1)[1]
            is_ok = (
                cite.normalized in source_cites
                or cite.normalized in allowed_docs
                or doc_id in source_text.lower()
            )
        else:
            ident = cite.normalized.split(":", 1)[1]
            is_ok = cite.normalized in source_cites or (f" {ident}" in f" {normalize_digits(source_text).lower()}")

        verified.append(cite.model_copy(update={"grounded": is_ok}))
        if not is_ok:
            fabricated.append(cite.raw)

    return verified, fabricated
