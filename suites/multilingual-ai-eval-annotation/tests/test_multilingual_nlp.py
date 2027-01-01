"""Tests for EN/HI/MR normalization, script detection, CMI, and bilingual parity."""

from __future__ import annotations

from ai_eval_suite.multilingual import audit_multilingual, normalize_text, profile_script
from ai_eval_suite.schemas import LanguageTag, MultilingualAuditRequest


def test_normalize_and_script_classification() -> None:
    norm, zw, folded = normalize_text("  रिफंड\u200b ५ दिन में\ufeff  ")
    assert norm == "रिफंड 5 दिन में"
    assert zw == 2 and folded == 1

    assert profile_script("Hello world from Python.").detected_language == LanguageTag.EN
    assert profile_script("मेरा रिफंड लंबित क्यों है?").detected_language == LanguageTag.HI
    assert profile_script("माझा परतावा 5 दिवसांत मिळेल का आणि माहिती आहे का?").detected_language == LanguageTag.MR
    assert profile_script("Mera refund kab aayega hai bhai").detected_language == LanguageTag.HINGLISH
    assert profile_script("Maza refund pending ahe कृपया तपासा").detected_language == LanguageTag.MR_EN
    assert profile_script("12345 !!!").detected_language == LanguageTag.UNKNOWN

    cm = profile_script("Mera refund 5 din se pending है")
    assert cm.cmi_score > 0.0


def test_multilingual_parity_and_warnings() -> None:
    ok = audit_multilingual(
        MultilingualAuditRequest(
            source_text="Why did my refund show pending after 5 days?",
            target_text="५ दिनों के बाद मेरा रिफंड लंबित क्यों है?",
        )
    )
    assert ok.number_match is True and (ok.parity_score or 0.0) >= 0.75

    bad = audit_multilingual(
        MultilingualAuditRequest(
            source_text="Do not retry payment 2 times for order 100.",
            target_text="भुगतान 20 बार पुनः प्रयास करें।",
            expected_language="hi",
        )
    )
    assert bad.number_match is False and (bad.parity_score or 0.0) < 0.5
    assert any("mismatch" in n.lower() for n in bad.parity_notes)

    tr = audit_multilingual(MultilingualAuditRequest(source_text="mera refund aur rifand pending nahi nahin hai"))
    assert tr.target is None and len(tr.transliteration_warnings) >= 2
