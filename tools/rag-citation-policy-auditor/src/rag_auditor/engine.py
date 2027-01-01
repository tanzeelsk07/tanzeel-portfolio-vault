from __future__ import annotations
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Dict, List

STOPWORDS = {
    "the","and","for","that","this","with","from","are","was","were","has","have","had",
    "will","can","may","your","our","you","not","but","into","after","before","when","then",
    "also","they","them","been","being","than","more","very","such","about","there","their",
}
EXCEPTIONS = ("except","unless","however","pending","no fixed","not guaranteed","holiday","dispute","subject to")


@dataclass(frozen=True)
class ClaimVerdict:
    index: int
    claim: str
    verdict: str
    lexical_overlap: float
    cosine_similarity: float
    evidence_clause: str
    reason: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def split_sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if len(s.strip()) > 8]


def tokenize(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9_]+", text.lower()) if len(t) > 2 and t not in STOPWORDS]


def cosine(a: List[str], b: List[str]) -> float:
    if not a or not b:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    dot = sum(ca[k] * cb[k] for k in ca.keys() & cb.keys())
    na = math.sqrt(sum(v * v for v in ca.values()))
    nb = math.sqrt(sum(v * v for v in cb.values()))
    return dot / max(1e-9, na * nb)


def audit_document(source_text: str, answer_text: str, overlap_threshold: float = 0.45) -> Dict[str, object]:
    src_sents = split_sentences(source_text)
    src_all_toks = tokenize(source_text)
    src_tok_set = set(src_all_toks)
    src_nums = set(re.findall(r"\b\d+(?:\.\d+)?\b", source_text))
    src_has_exc = any(t in source_text.lower() for t in EXCEPTIONS)

    verdicts: List[ClaimVerdict] = []
    supported = 0
    for idx, claim in enumerate(split_sentences(answer_text), 1):
        c_toks = tokenize(claim)
        c_set = set(c_toks)
        c_nums = set(re.findall(r"\b\d+(?:\.\d+)?\b", claim))
        best_sent, best_ov, best_cos = "", 0.0, 0.0
        for s in src_sents:
            st = tokenize(s)
            ov = len(c_set & set(st)) / max(1, len(c_set))
            cs = cosine(c_toks, st)
            if (ov + cs) > (best_ov + best_cos):
                best_sent, best_ov, best_cos = s, ov, cs

        global_ov = len(c_set & src_tok_set) / max(1, len(c_set))
        eff_ov = max(best_ov, global_ov * 0.9)
        bad_nums = sorted(c_nums - src_nums)
        has_abs = bool(re.search(r"\b(guaranteed|always|instant|automatically|fixed)\b", claim, re.I))
        has_exc = any(t in claim.lower() for t in EXCEPTIONS)

        if bad_nums:
            v, reason = "NUMERIC_MISMATCH", f"Claim cites number(s) {bad_nums} absent from source."
        elif has_abs and src_has_exc and not has_exc:
            v, reason = "EXCEPTION_MISSING", "Absolute/guarantee phrasing omits pending or exception caveat."
        elif eff_ov >= overlap_threshold or best_cos >= 0.55:
            v, reason = "SUPPORTED", f"Grounded (overlap {eff_ov*100:.0f}%, cosine {best_cos:.2f})."
            supported += 1
        else:
            v, reason = "UNSUPPORTED", f"Insufficient source evidence (overlap {eff_ov*100:.0f}%)."

        verdicts.append(ClaimVerdict(idx, claim, v, round(eff_ov, 3), round(best_cos, 3), best_sent or "(none)", reason))

    return {
        "summary": {
            "total_claims": len(verdicts),
            "supported": supported,
            "flagged": len(verdicts) - supported,
            "grounded_pct": round((supported / max(1, len(verdicts))) * 100.0, 1),
        },
        "claims": [v.to_dict() for v in verdicts],
    }
