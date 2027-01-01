"""Bilingual semantic parity, transliteration consistency, and numeric/negation checks."""

from __future__ import annotations

import re

from ..schemas import MultilingualAuditRequest, MultilingualAuditResponse
from .scripts import profile_script

_NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")

_NEGATION_TERMS = (
    "not", "no", "never", "cannot", "can't", "don't",
    "नहीं", "नाही", "ना", "मत", "nahi", "naahi",
)

_TRANSLIT_GROUPS: tuple[tuple[str, ...], ...] = (
    ("refund", "rifand", "rephand"),
    ("nahi", "nahin", "nahee"),
    ("kyun", "kyo", "kyu"),
    ("paisa", "paise"),
    ("ahe", "aahe"),
)

_INTENT_KEYWORDS: tuple[tuple[str, set[str]], ...] = (
    ("refund", {"refund", "रिफंड", "परतावा", "money back", "पैसे", "परत"}),
    ("tick_perf", {"tick", "frame", "फ्रेम", "actor", "एक्टर"}),
    ("order", {"order", "ऑर्डर", "delivery", "डिलिवरी", "वितरण"}),
    ("delay", {"delay", "pending", "लंबित", "प्रलंबित", "उशीर", "wait"}),
)


def _extract_numbers(text: str) -> list[str]:
    return sorted(m.replace(",", "") for m in _NUM_RE.findall(text))


def _has_negation(text: str) -> bool:
    low = text.lower()
    return any(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", low) for term in _NEGATION_TERMS)


def _check_transliteration(text: str) -> list[str]:
    low = text.lower()
    warnings: list[str] = []
    for variants in _TRANSLIT_GROUPS:
        found = [v for v in variants if re.search(rf"\b{re.escape(v)}\b", low)]
        if len(found) > 1:
            warnings.append(f"Inconsistent transliteration variants: {', '.join(found)}")
    return warnings


def audit_multilingual(req: MultilingualAuditRequest) -> MultilingualAuditResponse:
    """Profile source/target text and evaluate cross-script numeric, negation, and intent parity."""
    src_prof = profile_script(req.source_text)
    translit = _check_transliteration(src_prof.normalized_text)
    notes: list[str] = []

    if req.expected_language and src_prof.detected_language.value != req.expected_language.lower():
        notes.append(
            f"Source language mismatch: expected '{req.expected_language}', detected '{src_prof.detected_language.value}'."
        )

    if req.target_text is None:
        return MultilingualAuditResponse(
            source=src_prof,
            target=None,
            parity_score=None,
            number_match=None,
            transliteration_warnings=translit,
            parity_notes=notes,
        )

    tgt_prof = profile_script(req.target_text)
    translit.extend(_check_transliteration(tgt_prof.normalized_text))

    src_nums = _extract_numbers(src_prof.normalized_text)
    tgt_nums = _extract_numbers(tgt_prof.normalized_text)
    num_match = src_nums == tgt_nums

    score = 1.0
    if not num_match:
        score -= 0.40
        notes.append(f"Numeric mismatch: source={src_nums} vs target={tgt_nums}")

    src_neg = _has_negation(src_prof.normalized_text)
    tgt_neg = _has_negation(tgt_prof.normalized_text)
    if src_neg != tgt_neg:
        score -= 0.35
        notes.append(f"Polarity/negation mismatch: source_neg={src_neg} vs target_neg={tgt_neg}")

    src_low = src_prof.normalized_text.lower()
    tgt_low = tgt_prof.normalized_text.lower()
    src_intents = {name for name, kws in _INTENT_KEYWORDS if any(kw in src_low for kw in kws)}
    tgt_intents = {name for name, kws in _INTENT_KEYWORDS if any(kw in tgt_low for kw in kws)}
    if src_intents and src_intents != tgt_intents:
        missing = src_intents - tgt_intents
        if missing:
            score -= 0.25
            notes.append(f"Intent keyword drop in target: {sorted(missing)}")

    # Gentle length-expansion penalty (Indic scripts expand ~0.6x–1.7x vs English).
    ratio = len(tgt_prof.normalized_text) / max(1, len(src_prof.normalized_text))
    if ratio < 0.35 or ratio > 2.6:
        score -= 0.15
        notes.append(f"Extreme length ratio ({ratio:.2f}) indicates truncation or hallucinated padding.")

    return MultilingualAuditResponse(
        source=src_prof,
        target=tgt_prof,
        parity_score=round(max(0.0, score), 4),
        number_match=num_match,
        transliteration_warnings=translit,
        parity_notes=notes,
    )
