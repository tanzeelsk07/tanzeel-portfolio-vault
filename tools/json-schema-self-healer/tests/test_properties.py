"""Hypothesis property-based fuzz tests proving crash-freedom, valid JSON emission, and idempotency."""

from __future__ import annotations

import json

from hypothesis import given, settings
from hypothesis import strategies as st

from json_healer.coding_eval import get_preset_schema
from json_healer.patch import apply_rfc6902_patch, generate_rfc6902_patch
from json_healer.pipeline import heal_document
from json_healer.schemas import HealingPolicy

_DEFECT_SCHEMA = get_preset_schema("defect_report")


@settings(max_examples=120, deadline=None)
@given(raw=st.text(max_size=240))
def test_arbitrary_text_never_crashes_and_emits_valid_json(raw: str) -> None:
    res = heal_document(raw, None, policy=HealingPolicy.PERMISSIVE, include_diff=False, include_patch=False)
    assert res.status in {"valid", "repaired", "unrecoverable", "schema_invalid"}
    assert 0.0 <= res.confidence <= 1.0
    if res.repaired_text:
        reloaded = json.loads(res.repaired_text)
        assert reloaded == res.parsed


@settings(max_examples=100, deadline=None)
@given(
    tool=st.text(min_size=1, max_size=24, alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="_-")),
    line=st.integers(min_value=-50, max_value=1000),
    sev=st.sampled_from(["CRITICAL", "HIGH", "MEDIUM", "LOW", "CRITCAL", "BAD_SEV"]),
    wrap=st.booleans(),
    trailing=st.booleans(),
)
def test_healed_output_is_idempotent(tool: str, line: int, sev: str, wrap: bool, trailing: bool) -> None:
    comma = "," if trailing else ""
    body = f'{{tool: "{tool}", severity: "{sev}", line: {line}, fix: "Check line {line}"{comma}}}'
    raw = f"```json\n{body}\n```" if wrap else body
    first = heal_document(raw, _DEFECT_SCHEMA, policy=HealingPolicy.PERMISSIVE, include_diff=False, include_patch=True)
    if first.repaired_text:
        second = heal_document(
            first.repaired_text,
            _DEFECT_SCHEMA,
            policy=HealingPolicy.PERMISSIVE,
            include_diff=False,
            include_patch=False,
        )
        assert second.parsed == first.parsed
        assert second.ok == first.ok


@settings(max_examples=80, deadline=None)
@given(
    a=st.dictionaries(st.text(min_size=1, max_size=6), st.one_of(st.integers(), st.booleans(), st.text(max_size=12)), max_size=6),
    b=st.dictionaries(st.text(min_size=1, max_size=6), st.one_of(st.integers(), st.booleans(), st.text(max_size=12)), max_size=6),
)
def test_rfc6902_patch_always_reconstructs_target(a: dict[str, object], b: dict[str, object]) -> None:
    ops = generate_rfc6902_patch(a, b)
    assert apply_rfc6902_patch(a, ops) == b
