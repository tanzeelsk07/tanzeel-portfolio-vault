"""Script ratio detector, Gambäck & Das Code-Mixing Index (CMI), and EN/HI/MR classification."""

from __future__ import annotations

import re

from ..schemas import LanguageTag, ScriptProfile
from .normalize import normalize_text

_WORD_RE = re.compile(r"[^\s.,!?;:।\"'()\[\]{}]+")

_MARATHI_MARKERS = frozenset({
    "आहे", "आहेत", "नाही", "माझा", "माझी", "माझे", "तुमचा", "तुमची", "तुमचे",
    "कृपया", "परतावा", "दिवसांत", "झाले", "करून", "मिळेल", "माहिती", "आणि",
})
_HINDI_MARKERS = frozenset({
    "है", "हैं", "नहीं", "मेरा", "मेरी", "मेरे", "आपका", "आपकी", "आपके",
    "कृपया", "रिफंड", "दिवसों", "क्यों", "रहा", "जाँचें", "चल", "और", "कि", "क्या",
})


def _is_devanagari(ch: str) -> bool:
    code = ord(ch)
    return 0x0900 <= code <= 0x097F


def _is_latin_alpha(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z")


def _detect_language(
    norm: str,
    lat_count: int,
    dev_count: int,
    cmi: float,
) -> LanguageTag:
    if lat_count == 0 and dev_count == 0:
        return LanguageTag.UNKNOWN

    tokens = set(_WORD_RE.findall(norm))
    has_marathi_lla = "ळ" in norm
    mr_hits = sum(1 for t in tokens if t in _MARATHI_MARKERS) + (2 if has_marathi_lla else 0)
    hi_hits = sum(1 for t in tokens if t in _HINDI_MARKERS)

    dev_ratio = dev_count / max(1, lat_count + dev_count)
    lower_toks = {t.lower() for t in tokens}
    rom_hi = {"mera", "nahi", "kya", "kyun", "hai", "bhai", "paisa", "kab"}
    rom_mr = {"ahe", "nahi", "maza", "tumcha", "kasa", "kadhihi", "aahe", "krupa"}

    if dev_ratio >= 0.85:
        return LanguageTag.MR if mr_hits > hi_hits else LanguageTag.HI
    if dev_ratio <= 0.15:
        if lower_toks & rom_mr and ("ahe" in lower_toks or "aahe" in lower_toks or "maza" in lower_toks):
            return LanguageTag.MR_EN
        if len(lower_toks & rom_hi) >= 2:
            return LanguageTag.HINGLISH
        return LanguageTag.EN
    if cmi >= 10.0:
        mr_score = mr_hits + len(lower_toks & rom_mr)
        hi_score = hi_hits + len(lower_toks & rom_hi)
        return LanguageTag.MR_EN if mr_score > hi_score else LanguageTag.HINGLISH
    return LanguageTag.MIXED


def profile_script(text: str) -> ScriptProfile:
    """Profile Unicode script composition, CMI (0..100), language tag, and tokenizer efficiency."""
    norm, zw_removed, digits_folded = normalize_text(text)
    lat = sum(1 for ch in norm if _is_latin_alpha(ch))
    dev = sum(1 for ch in norm if _is_devanagari(ch) and not ("०" <= ch <= "९"))
    alpha_total = lat + dev
    lat_ratio = round(lat / alpha_total, 4) if alpha_total else 0.0
    dev_ratio = round(dev / alpha_total, 4) if alpha_total else 0.0

    # Word-level CMI: 100 * (1 - max(w_lang) / total_words)
    lat_words = 0
    dev_words = 0
    for tok in _WORD_RE.findall(norm):
        has_d = any(_is_devanagari(c) for c in tok)
        has_l = any(_is_latin_alpha(c) for c in tok)
        if has_d and not has_l:
            dev_words += 1
        elif has_l and not has_d:
            lat_words += 1
        elif has_d and has_l:
            lat_words += 1
            dev_words += 1
    w_total = lat_words + dev_words
    cmi = round(100.0 * (1.0 - (max(lat_words, dev_words) / w_total)), 2) if w_total > 0 else 0.0

    lang = _detect_language(norm, lat, dev, cmi)
    # Empirical BPE-like token density estimate: Devanagari averages ~45 tokens/100 chars vs ~25 for Latin.
    chars = max(1, len(norm))
    est_tokens = 25.0 * lat_ratio + 45.0 * dev_ratio + 15.0 * max(0.0, 1.0 - lat_ratio - dev_ratio)
    if chars == 0:
        est_tokens = 0.0

    return ScriptProfile(
        normalized_text=norm,
        detected_language=lang,
        latin_alpha_count=lat,
        devanagari_alpha_count=dev,
        latin_ratio=lat_ratio,
        devanagari_ratio=dev_ratio,
        cmi_score=cmi,
        zero_width_removed=zw_removed,
        digits_folded=digits_folded,
        est_tokens_per_100_chars=round(est_tokens, 2),
    )
