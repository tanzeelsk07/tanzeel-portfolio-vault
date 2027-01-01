"""Tests for citations, INR/lakhs/crores currency parsing, BM25, char n-grams, embedder, and claim verifier."""

from __future__ import annotations

from rag_auditor.grounding import (
    BM25Index,
    HashEmbedder,
    char_ngram_jaccard,
    cosine_similarity,
    extract_citations,
    extract_currencies,
    extract_dates,
    extract_entities,
    extract_numbers,
    verify_citations,
    verify_claims,
)
from rag_auditor.grounding.scorers import embed_cosine
from rag_auditor.schemas import ClaimVerdictCode


class TestGroundingAndCitations:
    def test_citation_extraction_and_fabrication_detection(self) -> None:
        src = "Clause 4.2: Refunds apply under Section 2(9) and [doc:policy-v1]. Article 14 guarantees fairness."
        cites = extract_citations(
            "Approved under Clause 4.2 [1], Section 2(9), Art. 14, [doc:policy-v1], and [doc:fake-99]."
        )
        kinds = {c.kind for c in cites}
        assert {"clause_ref", "numeric_bracket", "section_ref", "article_ref", "doc_ref"} == kinds
        verified, fabricated = verify_citations(cites, src, num_source_clauses=1, known_doc_ids=[])
        assert fabricated == ["[doc:fake-99]"]
        assert any(not c.grounded for c in verified)
        assert verify_citations([], src, num_source_clauses=1) == ([], [])

    def test_currency_numeric_date_and_entity_extraction(self) -> None:
        src = "Amount ₹2 lakhs or Rs. 1.5 crore and INR 5,000 dated 2026-10-15 with 18% GST. RBI rules apply."
        currs = extract_currencies(src)
        assert 200_000.0 in currs
        assert 15_000_000.0 in currs
        assert 5_000.0 in currs
        assert "2026-10-15" in extract_dates(src)
        assert "5000" in extract_numbers(src)
        ent = extract_entities(src + " Contact help@example.org PAN ABCDE1234F GSTIN 27ABCDE1234F1Z5")
        summary = ent.to_summary_dict()
        assert "RBI" in summary["regulators"]
        assert "help@example.org" in summary["emails"]
        assert "ABCDE1234F" in summary["pans"]
        assert "27ABCDE1234F1Z5" in summary["gstins"]

    def test_bm25_cosine_ngram_and_embedder_edge_cases(self) -> None:
        idx = BM25Index(["refund after inspection", "warranty covers defects", "renewal notice 30 days"])
        scores = idx.score_all("refund inspection")
        assert scores[0] > scores[1]
        assert BM25Index([]).score_all("test") == []
        assert cosine_similarity([], ["a"]) == 0.0
        assert char_ngram_jaccard("", "abc") == 0.0
        assert char_ngram_jaccard("hi", "hi") == 1.0
        emb = HashEmbedder(64)
        assert embed_cosine(emb, "refund inspection", "refund inspection") > 0.99
        assert embed_cosine(emb, "", "refund") == 0.0

    def test_verdicts_currency_date_contradiction_weak_and_marathi_warranty(self) -> None:
        src = "Clause 4.2: Refunds up to ₹5,000 are approved after inspection dated 2026-10-15."
        res_curr = verify_claims(src, "Refunds up to ₹9,999 are approved after inspection.")
        assert res_curr[0].verdict == ClaimVerdictCode.CURRENCY_MISMATCH

        res_date = verify_claims(src, "Refunds are approved starting 2027-01-01 after inspection.")
        assert res_date[0].verdict == ClaimVerdictCode.DATE_MISMATCH

        res_contra = verify_claims(src, "Refunds are not approved after inspection.")
        assert res_contra[0].verdict == ClaimVerdictCode.CONTRADICTION

        res_weak = verify_claims(src, "Refunds undergo standard policy checks periodically.")
        assert res_weak[0].verdict in {ClaimVerdictCode.WEAK, ClaimVerdictCode.UNSUPPORTED}

        # Marathi word 'हमीपत्र' (warranty) must NOT falsely fire 'हमी' (guarantee)
        mr_src = "कलम 2.4: हमीपत्र 12 महिन्यांसाठी ₹2 लाख पर्यंत उत्पादन दोष कव्हर करते। परंतु पाण्यामुळे झालेले नुकसान तपासणी अधीन वगळले जाते।"
        mr_ans = "हमीपत्र 12 महिन्यांसाठी ₹2 लाख पर्यंत उत्पादन दोष कव्हर करते।"
        mr_res = verify_claims(mr_src, mr_ans)
        assert mr_res[0].verdict == ClaimVerdictCode.SUPPORTED
