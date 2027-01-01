"""Hypothesis property-based fuzz tests for Unicode/Devanagari normalization, splitting, and citations."""

from __future__ import annotations

import unicodedata

from hypothesis import given, settings
from hypothesis import strategies as st

from rag_auditor.grounding import extract_citations
from rag_auditor.multilingual import detect_language, normalize_digits, normalize_unicode, split_claims
from rag_auditor.schemas import LanguageCode

_DEVA_AND_LATIN = st.text(
    alphabet=st.characters(
        whitelist_categories=("L", "N", "P", "Zs"),
        min_codepoint=0x20,
        max_codepoint=0x097F,
    ),
    max_size=180,
)


@settings(max_examples=120, deadline=None)
@given(text=_DEVA_AND_LATIN)
def test_unicode_norm_is_idempotent_and_nfc(text: str) -> None:
    once = normalize_unicode(text)
    twice = normalize_unicode(once)
    assert once == twice
    assert unicodedata.is_normalized("NFC", once)


@settings(max_examples=120, deadline=None)
@given(text=_DEVA_AND_LATIN)
def test_digit_folding_leaves_no_devanagari_digits(text: str) -> None:
    folded = normalize_digits(text)
    assert not any("\u0966" <= ch <= "\u096f" for ch in folded)


@settings(max_examples=100, deadline=None)
@given(text=_DEVA_AND_LATIN)
def test_claim_splitter_and_lang_detector_invariants(text: str) -> None:
    lang = detect_language(text)
    assert isinstance(lang, LanguageCode)
    spans = split_claims(text)
    for sp in spans:
        assert sp.start >= 0
        assert sp.end >= sp.start
        assert len(sp.text) >= 8


@settings(max_examples=100, deadline=None)
@given(text=st.text(max_size=200))
def test_citation_extractor_never_crashes_and_returns_ordered_spans(text: str) -> None:
    cites = extract_citations(text)
    starts = [c.start for c in cites]
    assert starts == sorted(starts)
    for c in cites:
        assert c.end > c.start
        assert c.raw
