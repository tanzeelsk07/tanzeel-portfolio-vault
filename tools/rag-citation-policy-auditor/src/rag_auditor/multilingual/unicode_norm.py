"""Unicode NFC normalization, Devanagari digit folding, and EN/HI/MR/Hinglish script detection."""

from __future__ import annotations

import re
import unicodedata

from ..schemas import LanguageCode

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_INVISIBLE_CHARS = re.compile(r"[\u200b\u200e\u200f\ufeff]")
_MULTI_SPACE = re.compile(r"[ \t\r\f\v]+")

_MARATHI_MARKERS = frozenset({
    "आहे", "आहेत", "नाही", "तुम्ही", "तुमचे", "पाहिजे", "परतावा", "रक्कम", "तक्रार",
    "अटी", "दिवस", "तास", "वगळता", "प्रलंबित", "मिळेल", "झाले", "केले", "हमी", "त्वरित",
    "किंवा", "आणि", "नुसार", "कलम", "शून्य", "तपासणी", "वाद",
})
_HINDI_MARKERS = frozenset({
    "है", "हैं", "नहीं", "आप", "आपका", "आपकी", "रुपये", "वापसी", "शर्तें", "कृपया",
    "होगा", "होगी", "मिलेगा", "गारंटी", "तुरंत", "लंबित", "अपवाद", "कोई", "या", "और",
    "धारा", "खंड", "जांच", "विवाद", "अंदर", "तक", "के", "की", "में", "से", "को",
})
_HINGLISH_MARKERS = frozenset({
    "hai", "hain", "nahi", "nhi", "aapka", "aapki", "aapko", "paisa", "paise", "wapas",
    "waapas", "turant", "pakka", "milta", "milega", "bina", "shartein", "shart", "ke",
    "ki", "ka", "mein", "aur", "agar", "jab", "tak", "diya", "jayega", "refund", "zyada",
    "kuch", "sirf", "koi", "hoga", "rahega", "karna", "hota",
})


def normalize_digits(text: str) -> str:
    """Fold Devanagari digits (०-९) into ASCII digits (0-9)."""
    return text.translate(_DEVANAGARI_DIGITS)


def normalize_unicode(text: str) -> str:
    """Apply Unicode NFC, strip BOM/LTR/ZWSP noise while preserving ZWJ/ZWNJ inside conjuncts."""
    cleaned = unicodedata.normalize("NFC", text)
    cleaned = _INVISIBLE_CHARS.sub("", cleaned)
    # Collapse horizontal whitespace per line while preserving paragraph newlines
    lines = [_MULTI_SPACE.sub(" ", ln).strip() for ln in cleaned.split("\n")]
    return "\n".join(lines).strip()


def detect_language(text: str) -> LanguageCode:
    """Classify text into en, hi, mr, or hinglish using script ratio and lexical markers."""
    norm = normalize_unicode(text)
    if not norm:
        return LanguageCode.EN

    deva_chars = sum(1 for ch in norm if "\u0900" <= ch <= "\u097f")
    latin_chars = sum(1 for ch in norm if ("a" <= ch.lower() <= "z"))
    total_alpha = max(1, deva_chars + latin_chars)
    deva_ratio = deva_chars / total_alpha

    # Marathi-specific retroflex 'ळ' (\u0933) or 'ऱ' (\u0931) strongly signals Marathi.
    if deva_ratio >= 0.25:
        tokens = set(re.findall(r"[\u0900-\u097f]+", norm))
        mr_hits = len(tokens & _MARATHI_MARKERS) + (3 if ("\u0933" in norm or "\u0931" in norm) else 0)
        hi_hits = len(tokens & _HINDI_MARKERS)
        if mr_hits > hi_hits:
            return LanguageCode.MR
        return LanguageCode.HI

    words = {w.lower() for w in re.findall(r"[a-zA-Z]+", norm)}
    hinglish_hits = len(words & _HINGLISH_MARKERS)
    if hinglish_hits >= 2 or (deva_chars > 0 and latin_chars > 0):
        return LanguageCode.HINGLISH
    return LanguageCode.EN
