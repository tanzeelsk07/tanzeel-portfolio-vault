"""Tests for Unicode normalization, Devanagari digit folding, script detection, and claim splitting."""

from __future__ import annotations

from rag_auditor.multilingual import (
    canonicalize_concept,
    detect_language,
    normalize_digits,
    normalize_unicode,
    split_claims,
)
from rag_auditor.schemas import LanguageCode


class TestMultilingualNlp:
    def test_unicode_normalization_and_digit_folding(self) -> None:
        raw = "\ufeffClause\u200b   4.2:\tRefund   ₹५,०००  within  ७  days."
        norm = normalize_unicode(raw)
        assert "\ufeff" not in norm
        assert "\u200b" not in norm
        assert "  " not in norm
        assert normalize_digits("₹५,००० / ७ दिन") == "₹5,000 / 7 दिन"

    def test_script_and_language_detection(self) -> None:
        assert detect_language("") == LanguageCode.EN
        assert detect_language("Refunds are reviewed after inspection.") == LanguageCode.EN
        assert detect_language("रिफंड ₹5,000 तक वापसी जांच के बाद मिलेगा।") == LanguageCode.HI
        assert detect_language("परतावा रक्कम तपासणी नंतर मिळेल आणि अटी लागू आहेत।") == LanguageCode.MR
        assert detect_language("Refund ₹5,000 tak return inspection ke baad milta hai.") == LanguageCode.HINGLISH

    def test_claim_splitter_legal_abbreviations_and_purna_viram(self) -> None:
        en_text = "Sec. 2(9) of the Act applies to Acme Ltd. payouts. Clause 4.2 sets ₹5.50 cap! However, disputes take longer?"
        spans = split_claims(en_text)
        assert len(spans) == 3
        assert "Sec. 2(9)" in spans[0].text
        assert "Acme Ltd." in spans[0].text
        assert "₹5.50" in spans[1].text

        hi_text = "खंड 4.2: रिफंड जांच के बाद होगा। कोई निश्चित समयसीमा नहीं है।\nचालान आवश्यक है॥"
        hi_spans = split_claims(hi_text)
        assert len(hi_spans) == 3
        assert hi_spans[0].text.endswith("।")
        assert split_claims("") == []

    def test_concept_canonicalization(self) -> None:
        assert canonicalize_concept("वापसी") == canonicalize_concept("परतावा") == canonicalize_concept("refund")
        assert canonicalize_concept("wapas") == "refund"
        assert canonicalize_concept("तपासणी") == canonicalize_concept("inspection")
