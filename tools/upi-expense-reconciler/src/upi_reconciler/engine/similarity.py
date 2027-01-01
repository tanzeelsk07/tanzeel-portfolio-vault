"""Merchant-string normalization and hybrid similarity scoring for fuzzy matching."""

from __future__ import annotations

import re

_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
_STOP_WORDS = frozenset({"pvt", "ltd", "private", "limited", "india", "upi", "pay", "paid", "to", "from", "store", "online", "payments", "services"})


def canonical_merchant(text: str) -> str:
    lowered = _NON_ALNUM_RE.sub(" ", (text or "").lower())
    tokens = [t for t in lowered.split() if t and t not in _STOP_WORDS]
    return " ".join(tokens)


def token_jaccard(a: str, b: str) -> float:
    ta = set(canonical_merchant(a).split())
    tb = set(canonical_merchant(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def levenshtein_ratio(a: str, b: str) -> float:
    sa = canonical_merchant(a)
    sb = canonical_merchant(b)
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    if sa == sb:
        return 1.0
    if len(sa) > len(sb):
        sa, sb = sb, sa
    prev = list(range(len(sa) + 1))
    for i, cb in enumerate(sb, start=1):
        curr = [i]
        for j, ca in enumerate(sa, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    dist = prev[-1]
    return max(0.0, 1.0 - dist / max(len(sa), len(sb)))


def merchant_similarity(a: str, b: str, *, vpa: str = "") -> float:
    """Blend token Jaccard and Levenshtein similarity, factoring optional VPA local part."""
    candidates = [b]
    j_score = max((token_jaccard(a, c) for c in candidates), default=0.0)
    l_score = max((levenshtein_ratio(a, c) for c in candidates), default=0.0)
    if vpa and "@" in vpa:
        local = vpa.split("@", 1)[0].replace(".", " ").replace("_", " ")
        j_score = max(j_score, token_jaccard(local, b))
        l_score = max(l_score, levenshtein_ratio(local, b))
    if canonical_merchant(a) and canonical_merchant(b) and (
        canonical_merchant(a) in canonical_merchant(b) or canonical_merchant(b) in canonical_merchant(a)
    ):
        return round(max(0.85, 0.55 * j_score + 0.45 * l_score), 4)
    return round(0.55 * j_score + 0.45 * l_score, 4)
