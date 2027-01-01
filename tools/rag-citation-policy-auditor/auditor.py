#!/usr/bin/env python3
"""
rag-citation-policy-auditor — Zero-dependency Python CLI for sentence-level
RAG claim verification against source policies, contracts, or technical docs.

Flags:
  - SUPPORTED (high lexical grounding & numeric consistency)
  - NUMERIC_MISMATCH (claims a number/day count absent from the source)
  - EXCEPTION_MISSING (source mentions an exception/pending caveat omitted by claim)
  - UNSUPPORTED (low source overlap / needs evidence)

Usage:
  python3 auditor.py --source source.txt --answer answer.txt --format md
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "are", "was", "were", "has", "have", "had",
    "will", "can", "may", "your", "our", "you", "not", "but", "into", "after", "before", "when", "then",
    "also", "they", "them", "been", "being", "than", "more", "very", "such", "about", "there", "their",
}
EXCEPTION_TERMS = ("except", "unless", "however", "pending", "no fixed", "not guaranteed", "holiday", "dispute")


def split_sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if len(s.strip()) > 8]


def _tokens(text: str) -> set:
    return {t for t in re.findall(r"[a-z0-9_]+", text.lower()) if len(t) > 2 and t not in STOPWORDS}


def _numbers(text: str) -> set:
    return set(re.findall(r"\b\d+(?:\.\d+)?\b", text))


def audit_answer(source_text: str, answer_text: str) -> Dict[str, object]:
    src_sents = split_sentences(source_text)
    src_tokens_all = _tokens(source_text)
    src_numbers_all = _numbers(source_text)
    src_has_exception = any(t in source_text.lower() for t in EXCEPTION_TERMS)

    claims = split_sentences(answer_text)
    results: List[Dict[str, object]] = []
    supported = 0

    for idx, claim in enumerate(claims, 1):
        c_toks = _tokens(claim)
        c_nums = _numbers(claim)
        best_sent = ""
        best_score = 0.0
        for s in src_sents:
            st = _tokens(s)
            if not c_toks:
                continue
            ov = len(c_toks & st) / len(c_toks)
            if ov > best_score:
                best_score = ov
                best_sent = s

        global_ov = len(c_toks & src_tokens_all) / max(1, len(c_toks))
        score = max(best_score, global_ov * 0.9)
        unmatched_nums = sorted(c_nums - src_numbers_all)
        claim_mentions_guarantee = bool(re.search(r"\b(guaranteed|always|instant|automatically|fixed)\b", claim, re.I))
        claim_mentions_exception = any(t in claim.lower() for t in EXCEPTION_TERMS)

        if unmatched_nums:
            verdict = "NUMERIC_MISMATCH"
            reason = f"Claim cites number(s) {unmatched_nums} not present in source document."
        elif claim_mentions_guarantee and src_has_exception and not claim_mentions_exception:
            verdict = "EXCEPTION_MISSING"
            reason = "Claim uses absolute/guarantee wording while source contains pending/exception caveats."
        elif score >= 0.45:
            verdict = "SUPPORTED"
            reason = f"High lexical grounding ({score*100:.0f}% overlap with source clause)."
            supported += 1
        else:
            verdict = "UNSUPPORTED"
            reason = f"Low source grounding ({score*100:.0f}% overlap) — needs supporting citation."

        results.append({
            "index": idx,
            "claim": claim,
            "verdict": verdict,
            "overlap": round(score, 3),
            "evidence_clause": best_sent or "(no close clause found)",
            "reason": reason,
        })

    grounded_pct = round((supported / max(1, len(results))) * 100, 1)
    return {
        "summary": {
            "total_claims": len(results),
            "supported": supported,
            "flagged": len(results) - supported,
            "grounded_pct": grounded_pct,
        },
        "claims": results,
    }


def format_markdown(report: Dict[str, object]) -> str:
    s = report["summary"]
    lines = [
        "# RAG Citation & Policy Audit Report",
        "",
        f"- **Total Claims:** {s['total_claims']} | **Supported:** {s['supported']} | **Flagged:** {s['flagged']} | **Groundedness:** {s['grounded_pct']}%",
        "",
        "| # | Verdict | Overlap | Claim | Reason |",
        "| -: | :--- | -: | :--- | :--- |",
    ]
    for c in report["claims"]:
        lines.append(f"| {c['index']} | `{c['verdict']}` | {c['overlap']*100:.0f}% | {c['claim']} | {c['reason']} |")
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Verify AI answer claims against a source document.")
    ap.add_argument("--source", required=True, type=Path)
    ap.add_argument("--answer", required=True, type=Path)
    ap.add_argument("--format", choices=("json", "md"), default="md")
    args = ap.parse_args(argv)
    rep = audit_answer(args.source.read_text(encoding="utf-8"), args.answer.read_text(encoding="utf-8"))
    print(json.dumps(rep, indent=2, ensure_ascii=False) if args.format == "json" else format_markdown(rep), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
