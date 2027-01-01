"""Devanagari and Latin script-aware atomic claim splitter with legal abbreviation guards."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .unicode_norm import normalize_unicode

_ABBREVIATIONS: frozenset[str] = frozenset({
    "sec", "cl", "art", "no", "nos", "rs", "dr", "mr", "mrs", "ms", "prof",
    "ltd", "pvt", "inc", "llp", "co", "corp", "vs", "v", "eg", "ie", "etc",
    "viz", "vol", "fig", "para", "ref", "st", "hon", "sr", "jr",
})

# Sentence boundary punctuation: Latin . ! ? and Devanagari purna/deergha viram । ॥
_BOUNDARY_CHARS = frozenset({".", "!", "?", "।", "॥"})


@dataclass(frozen=True)
class ClaimSpan:
    text: str
    start: int
    end: int


def _ends_with_abbreviation(prefix: str) -> bool:
    m = re.search(r"([A-Za-z]+)$", prefix)
    if not m:
        return False
    word = m.group(1).lower()
    if word in _ABBREVIATIONS:
        return True
    # Guard single uppercase initials like "A. K. Verma"
    return len(word) == 1 and m.group(1).isupper()


def _is_decimal_dot(text: str, pos: int) -> bool:
    return (
        text[pos] == "."
        and pos > 0
        and pos + 1 < len(text)
        and text[pos - 1].isdigit()
        and text[pos + 1].isdigit()
    )


def split_claims(text: str, *, min_chars: int = 8) -> list[ClaimSpan]:
    """Split English, Hindi, Marathi, or Hinglish prose into atomic claim spans."""
    norm = normalize_unicode(text)
    if not norm:
        return []

    spans: list[ClaimSpan] = []
    start = 0
    n = len(norm)
    i = 0

    while i < n:
        ch = norm[i]
        if ch == "\n":
            chunk = norm[start:i].strip()
            if len(chunk) >= min_chars:
                offset = norm.find(chunk, start, i)
                spans.append(ClaimSpan(chunk, offset, offset + len(chunk)))
            start = i + 1
            i += 1
            continue

        if ch in _BOUNDARY_CHARS:
            if ch == "." and (_is_decimal_dot(norm, i) or _ends_with_abbreviation(norm[max(0, i - 12):i])):
                i += 1
                continue
            # Require end-of-text or whitespace after punctuation (avoids splitting URLs/domains)
            next_ch = norm[i + 1] if i + 1 < n else " "
            if next_ch.isspace() or next_ch in {'"', "'", ")", "]", "।", "॥"}:
                end_pos = i + 1
                chunk = norm[start:end_pos].strip()
                if len(chunk) >= min_chars:
                    offset = norm.find(chunk, start, end_pos)
                    spans.append(ClaimSpan(chunk, offset, offset + len(chunk)))
                start = end_pos
                while start < n and norm[start] in {" ", "\t"}:
                    start += 1
                i = start
                continue
        i += 1

    tail = norm[start:].strip()
    if len(tail) >= min_chars:
        offset = norm.find(tail, start)
        spans.append(ClaimSpan(tail, offset, offset + len(tail)))
    return spans
