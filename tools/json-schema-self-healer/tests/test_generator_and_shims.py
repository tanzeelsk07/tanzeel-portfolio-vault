"""Tests covering the 12-taxonomy generator, compatibility shims, and custom exceptions."""

from __future__ import annotations

from json_healer.exceptions import HealerError
from json_healer.generator import ALL_TAXONOMIES, generate_adversarial_suite
from json_healer.repair import repair_text, unified_diff
from json_healer.validator import validate


def test_generator_covers_all_12_taxonomies() -> None:
    cases = generate_adversarial_suite(per_taxonomy=25, seed=99, realistic_hard_cases=True)
    assert len(cases) == 25 * len(ALL_TAXONOMIES)
    seen = {c.taxonomy for c in cases}
    assert seen == set(ALL_TAXONOMIES)
    assert any(c.expected_recoverable for c in cases)
    assert any(not c.expected_recoverable for c in cases)


def test_repair_and_validator_shims() -> None:
    txt, steps = repair_text("{a: True,}")
    assert '"a": true' in txt
    assert steps
    bad_txt, _ = repair_text("plain prose only")
    assert bad_txt == "plain prose only"
    assert "@@" in unified_diff("a\n", "b\n")
    assert validate({"x": 1}, {"type": "object", "required": ["x"]}) == []


def test_healer_error_overrides() -> None:
    err = HealerError("custom", error_code="CUSTOM_CODE", http_status=422)
    assert err.error_code == "CUSTOM_CODE"
    assert err.http_status == 422
    assert err.message == "custom"
