"""Multilingual tokenizer, cosine similarity, BM25 Okapi index, char n-grams, and embedder interface."""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from typing import Protocol

from ..multilingual.stopwords import STOPWORDS_ALL, canonicalize_concept
from ..multilingual.unicode_norm import normalize_digits, normalize_unicode

# Matches Latin word tokens and Devanagari word sequences (including matras & virama)
_TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+|[\u0900-\u097f]+")


def tokenize_multilingual(text: str, *, canonicalize: bool = True) -> list[str]:
    """Tokenize Latin and Devanagari text, dropping stopwords and folding optional concepts."""
    norm = normalize_digits(normalize_unicode(text))
    tokens: list[str] = []
    for raw in _TOKEN_RE.findall(norm):
        low = raw.lower()
        if low in STOPWORDS_ALL:
            continue
        if len(low) <= 2 and not any("\u0900" <= ch <= "\u097f" for ch in low) and not low.isdigit():
            continue
        tokens.append(canonicalize_concept(low) if canonicalize else low)
    return tokens


def cosine_similarity(a: list[str], b: list[str]) -> float:
    """Compute bag-of-tokens cosine similarity bounded in [0.0, 1.0]."""
    if not a or not b:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    dot = sum(ca[k] * cb[k] for k in ca.keys() & cb.keys())
    na = math.sqrt(sum(v * v for v in ca.values()))
    nb = math.sqrt(sum(v * v for v in cb.values()))
    return float(dot / max(1e-9, na * nb))


def _char_ngrams(text: str, n: int = 4) -> set[str]:
    cleaned = re.sub(r"\s+", " ", normalize_unicode(text).lower())
    if len(cleaned) < n:
        return {cleaned} if cleaned else set()
    return {cleaned[i : i + n] for i in range(len(cleaned) - n + 1)}


def char_ngram_jaccard(a: str, b: str, *, n: int = 4) -> float:
    """Character n-gram Jaccard similarity resilient to inflected Hindi/Marathi morphology."""
    ga, gb = _char_ngrams(a, n), _char_ngrams(b, n)
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / max(1, len(ga | gb))


class BM25Index:
    """Lightweight Okapi BM25 retriever over source clauses."""

    def __init__(self, documents: list[str], *, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.docs = documents
        self.doc_tokens = [tokenize_multilingual(doc) for doc in documents]
        self.doc_tfs = [Counter(toks) for toks in self.doc_tokens]
        self.doc_lens = [len(toks) for toks in self.doc_tokens]
        self.avgdl = (sum(self.doc_lens) / len(self.doc_lens)) if self.doc_lens else 1.0
        self.n_docs = len(documents)
        df: Counter[str] = Counter()
        for tf in self.doc_tfs:
            for term in tf:
                df[term] += 1
        self.idf: dict[str, float] = {
            term: math.log(1.0 + (self.n_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def score_all(self, query: str) -> list[float]:
        if not self.docs:
            return []
        q_toks = tokenize_multilingual(query)
        scores: list[float] = []
        for idx, tf in enumerate(self.doc_tfs):
            dl = self.doc_lens[idx]
            denom_norm = self.k1 * (1.0 - self.b + self.b * (dl / max(1.0, self.avgdl)))
            score = 0.0
            for term in q_toks:
                if term not in tf:
                    continue
                f = tf[term]
                score += self.idf.get(term, 0.0) * (f * (self.k1 + 1.0)) / (f + denom_norm)
            scores.append(score)
        return scores


class DenseEmbedder(Protocol):
    """Pluggable interface for external dense embedding models (e.g., E5/BGE/Gemini)."""

    def embed(self, text: str) -> list[float]: ...


class HashEmbedder:
    """Deterministic zero-dependency feature-hashing embedder over canonical concepts and n-grams."""

    def __init__(self, dims: int = 128) -> None:
        self.dims = dims

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dims
        feats = tokenize_multilingual(text) + list(_char_ngrams(text, 3))[:48]
        if not feats:
            return vec
        for feat in feats:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dims
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec


def embed_cosine(embedder: DenseEmbedder, a: str, b: str) -> float:
    va, vb = embedder.embed(a), embedder.embed(b)
    if not va or not vb or len(va) != len(vb):
        return 0.0
    dot = sum(x * y for x, y in zip(va, vb, strict=True))
    na = math.sqrt(sum(x * x for x in va))
    nb = math.sqrt(sum(y * y for y in vb))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return max(0.0, min(1.0, (dot / (na * nb))))
