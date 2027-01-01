"""Hypothesis property-based tests for WCAG symmetry, bounds, OKLCH round-trip, and remediation."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from token_studio.color_science import (
    apca_contrast,
    contrast_ratio,
    delta_e_oklab,
    hex_to_oklch,
    oklch_to_hex,
    rel_luminance,
    remediate_oklch,
    rgb_to_hex,
)

_HEX_STRAT = st.tuples(
    st.integers(0, 255),
    st.integers(0, 255),
    st.integers(0, 255),
).map(lambda rgb: rgb_to_hex(*rgb))


@given(fg=_HEX_STRAT, bg=_HEX_STRAT)
@settings(max_examples=120, deadline=None)
def test_wcag_symmetry_and_bounds(fg: str, bg: str) -> None:
    r1 = contrast_ratio(fg, bg)
    r2 = contrast_ratio(bg, fg)
    assert r1 == r2
    assert 1.0 <= r1 <= 21.0
    assert 0.0 <= rel_luminance(fg) <= 1.0
    assert delta_e_oklab(fg, bg) == delta_e_oklab(bg, fg)
    assert abs(apca_contrast(fg, bg)) <= 108.0


@given(hx=_HEX_STRAT)
@settings(max_examples=120, deadline=None)
def test_oklch_round_trip_stability(hx: str) -> None:
    cap_l, c, h = hex_to_oklch(hx)
    rebuilt = oklch_to_hex(cap_l, c, h, preserve_hue=True)
    # 8-bit quantization round-trip in OKLab must be visually indistinguishable (< 0.015).
    assert delta_e_oklab(hx, rebuilt) <= 0.015


@given(fg=_HEX_STRAT)
@settings(max_examples=80, deadline=None)
def test_remediation_guarantees_aa_on_extreme_surfaces(fg: str) -> None:
    for bg in ("#06090e", "#ffffff"):
        res = remediate_oklch(fg, bg, target_wcag=4.5, lock_chroma=False)
        assert res.achieved
        assert res.wcag_after >= 4.5
        assert res.fg_after.startswith("#") and len(res.fg_after) == 7
