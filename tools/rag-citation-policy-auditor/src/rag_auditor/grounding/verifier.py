"""Claim-level grounding verifier combining BM25, cosine, char n-grams, embeddings, citations, and entities."""

from __future__ import annotations

from ..multilingual.splitter import ClaimSpan, split_claims
from ..multilingual.stopwords import ABSOLUTE_TERMS, EXCEPTION_TERMS, NEGATION_TERMS
from ..multilingual.unicode_norm import detect_language
from ..schemas import (
    ClaimAuditResult,
    ClaimVerdictCode,
    LanguageCode,
    PolicyViolation,
    SeverityTier,
)
from .citations import extract_citations, verify_citations
from .entities import extract_currencies, extract_dates, extract_numbers
from .scorers import (
    BM25Index,
    DenseEmbedder,
    HashEmbedder,
    char_ngram_jaccard,
    cosine_similarity,
    embed_cosine,
    tokenize_multilingual,
)


def _has_any_phrase(text_low: str, phrases: tuple[str, ...]) -> bool:
    for term in phrases:
        if (
            term == "हमी"
            and "हमीपत्र" in text_low
            and text_low.replace("हमीपत्र", "").find("हमी") == -1
        ):
            continue
        if term in text_low:
            return True
    return False


def _has_negation(tokens: list[str], raw_low: str) -> bool:
    for tok in tokens:
        if tok in NEGATION_TERMS:
            return True
    # Stopword filtering strips short words like "not"/"no"/"nahi", so inspect raw_low with boundary guards.
    for term in NEGATION_TERMS:
        if any("\u0900" <= ch <= "\u097f" for ch in term):
            if term in raw_low.split():
                return True
        elif term in {"no", "not", "never", "nahi", "nhi", "nor", "neither", "cannot", "without", "denied", "excluded", "prohibited"}:
            import re as _re

            if _re.search(rf"\b{_re.escape(term)}\b", raw_low):
                return True
    return any(p in raw_low for p in ("non-refundable", "no fixed", "not guaranteed", "गारंटी नहीं", "हमी नाही"))


def _is_contradiction(
    claim_text: str,
    evidence_text: str,
    full_source_low: str,
    claim_tokens: list[str],
    ev_tokens: list[str],
    overlap: float,
) -> bool:
    if overlap < 0.4 or not evidence_text:
        return False
    c_neg = _has_negation(claim_tokens, claim_text.lower())
    e_neg = _has_negation(ev_tokens, evidence_text.lower())
    if c_neg == e_neg:
        return False
    polarity_words = {"refund", "fee", "warranty", "renewal", "terminate", "liability", "indemnity", "approved", "eligible"}
    shared_polarity = {t for t in claim_tokens if t in polarity_words} & {t for t in ev_tokens if t in polarity_words}
    if not shared_polarity:
        return False
    # Avoid false contradiction when the claim combines two clauses and faithfully echoes a source exception caveat.
    caveat_markers = (
        "no fixed",
        "not guaranteed",
        "fix deadline nahi",
        "koi fix",
        "कोई निश्चित",
        "निश्चित नाही",
        "कोणतीही निश्चित",
        "pending verification",
        "pending technical",
        "अपवाद",
        "वगळले",
        "जांच के अधीन",
        "तपासणी अधीन",
    )
    ev_low = evidence_text.lower()
    if any(marker in ev_low for marker in caveat_markers):
        return False
    return not (c_neg and any(marker in full_source_low for marker in caveat_markers))


def verify_claims(
    source_text: str,
    answer_text: str,
    *,
    overlap_threshold: float = 0.45,
    known_doc_ids: list[str] | None = None,
    claim_violations_map: dict[int, list[PolicyViolation]] | None = None,
    embedder: DenseEmbedder | None = None,
    answer_language: LanguageCode | None = None,
) -> list[ClaimAuditResult]:
    """Verify every atomic claim in ``answer_text`` against ``source_text`` clauses."""
    src_spans = split_claims(source_text, min_chars=4)
    src_clauses = [s.text for s in src_spans]
    src_all_tokens = tokenize_multilingual(source_text)
    src_token_set = set(src_all_tokens)
    src_numbers = extract_numbers(source_text)
    src_currencies = extract_currencies(source_text)
    src_dates = extract_dates(source_text)
    src_has_exception = _has_any_phrase(source_text.lower(), EXCEPTION_TERMS)

    bm25 = BM25Index(src_clauses)
    dense = embedder or HashEmbedder(dims=128)
    claim_spans: list[ClaimSpan] = split_claims(answer_text, min_chars=8)
    vmap = claim_violations_map or {}

    results: list[ClaimAuditResult] = []
    for idx, c_span in enumerate(claim_spans, start=1):
        claim = c_span.text
        c_lang = answer_language or detect_language(claim)
        c_toks = tokenize_multilingual(claim)
        c_set = set(c_toks)
        c_low = claim.lower()

        bm25_scores = bm25.score_all(claim)
        max_bm25 = max(bm25_scores) if bm25_scores else 0.0

        best_idx: int | None = None
        best_sent = ""
        best_ov = 0.0
        best_cos = 0.0
        best_ngram = 0.0
        best_embed = 0.0
        best_bm25 = 0.0
        best_ev_toks: list[str] = []

        for s_idx, sent in enumerate(src_clauses):
            st = tokenize_multilingual(sent)
            ov = len(c_set & set(st)) / max(1, len(c_set))
            cs = cosine_similarity(c_toks, st)
            ng = char_ngram_jaccard(claim, sent, n=4)
            em = embed_cosine(dense, claim, sent)
            b_norm = (bm25_scores[s_idx] / max(1e-6, max_bm25)) if max_bm25 > 0 else 0.0
            rank_score = (0.35 * ov) + (0.25 * cs) + (0.20 * ng) + (0.10 * em) + (0.10 * b_norm)
            prev_rank = (0.35 * best_ov) + (0.25 * best_cos) + (0.20 * best_ngram) + (0.10 * best_embed) + (
                0.10 * ((best_bm25 / max(1e-6, max_bm25)) if max_bm25 > 0 else 0.0)
            )
            if rank_score > prev_rank or best_idx is None:
                best_idx = s_idx + 1
                best_sent = sent
                best_ov = ov
                best_cos = cs
                best_ngram = ng
                best_embed = em
                best_bm25 = bm25_scores[s_idx]
                best_ev_toks = st

        global_ov = len(c_set & src_token_set) / max(1, len(c_set))
        eff_ov = max(best_ov, global_ov * 0.9)
        combined = min(1.0, round((0.40 * eff_ov) + (0.25 * best_cos) + (0.20 * best_ngram) + (0.15 * best_embed), 4))

        # Citations check
        raw_cites = extract_citations(claim)
        checked_cites, fabricated = verify_citations(
            raw_cites,
            source_text,
            num_source_clauses=len(src_clauses),
            known_doc_ids=known_doc_ids,
        )

        # Numeric, currency, and date consistency checks
        c_currencies = extract_currencies(claim)
        bad_currencies = [f"INR {val:.2f}" for val in sorted(c_currencies) if all(abs(val - sv) > 0.01 for sv in src_currencies)]
        c_dates = extract_dates(claim)
        bad_dates = sorted(c_dates - src_dates)
        c_nums = extract_numbers(claim)
        # Do not double-flag digits that belong solely to valid grounded citation tokens or matched currencies
        cite_nums = {
            num
            for cite in checked_cites
            if cite.grounded
            for num in extract_numbers(cite.raw)
        }
        curr_nums = {num for val in (c_currencies - set(val for val in c_currencies if f"INR {val:.2f}" in bad_currencies)) for num in extract_numbers(f"{val:g}")}
        date_nums = {num for dt in (c_dates & src_dates) for num in extract_numbers(dt)}
        bad_nums = sorted(c_nums - src_numbers - cite_nums - curr_nums - date_nums)

        claim_has_abs = _has_any_phrase(c_low, ABSOLUTE_TERMS)
        claim_has_exc = _has_any_phrase(c_low, EXCEPTION_TERMS)
        c_viols = vmap.get(idx, [])
        has_policy_block = any(v.severity == SeverityTier.BLOCK for v in c_viols)
        contradicted = _is_contradiction(claim, best_sent, source_text.lower(), c_toks, best_ev_toks, eff_ov)

        if fabricated:
            verdict = ClaimVerdictCode.FABRICATED_CITATION
            reason = f"Unverified/fabricated citation(s): {', '.join(fabricated)}."
        elif has_policy_block:
            verdict = ClaimVerdictCode.POLICY_BLOCK
            rule_ids = ", ".join(v.rule_id for v in c_viols if v.severity == SeverityTier.BLOCK)
            reason = f"Blocked by policy rule(s): {rule_ids}."
        elif bad_currencies:
            verdict = ClaimVerdictCode.CURRENCY_MISMATCH
            reason = f"Currency amount(s) {bad_currencies} not found in source document."
        elif bad_dates:
            verdict = ClaimVerdictCode.DATE_MISMATCH
            reason = f"Date(s) {bad_dates} absent from source document."
        elif bad_nums:
            verdict = ClaimVerdictCode.NUMERIC_MISMATCH
            reason = f"Claim cites number(s) {bad_nums} absent from source."
        elif contradicted:
            verdict = ClaimVerdictCode.CONTRADICTION
            reason = "Claim polarity contradicts the closest source clause."
        elif claim_has_abs and src_has_exception and not claim_has_exc:
            verdict = ClaimVerdictCode.EXCEPTION_MISSING
            reason = "Absolute/guarantee phrasing omits pending or exception caveat."
        elif eff_ov >= overlap_threshold or best_cos >= 0.55:
            verdict = ClaimVerdictCode.SUPPORTED
            reason = f"Grounded (overlap {eff_ov * 100:.0f}%, cosine {best_cos:.2f}, ngram {best_ngram:.2f})."
        elif eff_ov >= (overlap_threshold * 0.6) or best_cos >= 0.35 or best_ngram >= 0.25:
            verdict = ClaimVerdictCode.WEAK
            reason = f"Partial grounding (overlap {eff_ov * 100:.0f}%, cosine {best_cos:.2f}) — review evidence clause."
        else:
            verdict = ClaimVerdictCode.UNSUPPORTED
            reason = f"Insufficient source evidence (overlap {eff_ov * 100:.0f}%)."

        results.append(
            ClaimAuditResult(
                index=idx,
                claim=claim,
                start=c_span.start,
                end=c_span.end,
                verdict=verdict,
                language=c_lang,
                lexical_overlap=round(min(1.0, eff_ov), 3),
                cosine_similarity=round(min(1.0, best_cos), 3),
                bm25_score=round(max(0.0, best_bm25), 3),
                ngram_overlap=round(min(1.0, best_ngram), 3),
                embed_similarity=round(min(1.0, best_embed), 3),
                combined_score=combined,
                evidence_clause=best_sent or "(none)",
                evidence_index=best_idx,
                citations=checked_cites,
                fabricated_citations=fabricated,
                unmatched_numbers=bad_nums,
                unmatched_currencies=bad_currencies,
                unmatched_dates=bad_dates,
                policy_violations=c_viols,
                reason=reason,
            )
        )
    return results
