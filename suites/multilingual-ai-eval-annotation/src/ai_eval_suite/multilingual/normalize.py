"""Unicode NFC normalization, Devanagari digit folding, and zero-width sanitization."""

from __future__ import annotations

import unicodedata

_ZERO_WIDTH_CHARS = frozenset({"\u200b", "\u200c", "\u200d", "\u200e", "\u200f", "\ufeff", "\u2060"})
_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def normalize_text(text: str) -> tuple[str, int, int]:
    """Normalize text idempotently (NFC + zero-width strip + Devanagari digits -> ASCII).

    Returns ``(normalized_text, zero_width_removed, digits_folded)``.
    """
    nfc = unicodedata.normalize("NFC", text)
    zw_removed = 0
    cleaned_chars: list[str] = []
    for ch in nfc:
        if ch in _ZERO_WIDTH_CHARS:
            zw_removed += 1
        else:
            cleaned_chars.append(ch)
    stripped = "".join(cleaned_chars)
    digits_folded = sum(1 for ch in stripped if "०" <= ch <= "९")
    folded = stripped.translate(_DEVANAGARI_DIGITS)
    return " ".join(folded.split()), zw_removed, digits_folded
