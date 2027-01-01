"""Unit tests for sRGB/OKLab/OKLCH conversions, WCAG 2.1, APCA Lc, remediation, and CVD."""

from __future__ import annotations

import pytest

from token_studio.color_science import (
    apca_contrast,
    audit_cvd_palette,
    audit_palette_full,
    contrast_ratio,
    delta_e_oklab,
    grade_apca,
    grade_contrast,
    hex_to_oklch,
    hex_to_rgb,
    linear_to_oklab,
    linear_to_srgb,
    oklab_to_linear,
    oklab_to_oklch,
    oklch_to_hex,
    oklch_to_oklab,
    rel_luminance,
    remediate_oklch,
    rgb_to_hex,
    simulate_cvd,
    srgb_to_linear,
    suggest_passing_fg,
)
from token_studio.exceptions import InvalidColorError


def test_hex_parsing_and_errors() -> None:
    assert hex_to_rgb("#fff") == (255, 255, 255)
    assert hex_to_rgb("06090e") == (6, 9, 14)
    assert rgb_to_hex(-5, 128, 999) == "#0080ff"
    with pytest.raises(InvalidColorError):
        hex_to_rgb("#12345")
    with pytest.raises(InvalidColorError):
        hex_to_rgb("zzzzzz")


def test_srgb_oklab_oklch_roundtrip() -> None:
    for hx in ("#06090e", "#f6f1e7", "#ff6b35", "#5ce1e6", "#0b57d0", "#808080"):
        cap_l, c, h = hex_to_oklch(hx)
        assert 0.0 <= cap_l <= 1.0
        assert c >= 0.0
        assert 0.0 <= h < 360.0
        assert oklch_to_hex(cap_l, c, h) == hx
    assert abs(srgb_to_linear(linear_to_srgb(0.42)) - 0.42) < 1e-6
    la, aa, ba = linear_to_oklab(0.2, 0.4, 0.6)
    r, g, b = oklab_to_linear(la, aa, ba)
    assert abs(r - 0.2) < 1e-5 and abs(g - 0.4) < 1e-5 and abs(b - 0.6) < 1e-5
    ll, cc, hh = oklab_to_oklch(la, aa, ba)
    _, a2, b2 = oklch_to_oklab(ll, cc, hh)
    assert abs(aa - a2) < 1e-6 and abs(ba - b2) < 1e-6
    assert delta_e_oklab("#ff0000", "#ff0000") == 0.0
    assert delta_e_oklab("#000000", "#ffffff") > 0.9


def test_out_of_gamut_oklch_binary_search() -> None:
    # Extreme chroma forces gamut binary search fallback while remaining valid 6-digit hex.
    hx = oklch_to_hex(0.75, 0.65, 145.0, preserve_hue=True)
    assert hx.startswith("#") and len(hx) == 7
    assert oklch_to_hex(0.75, 0.65, 145.0, preserve_hue=False).startswith("#")


def test_wcag_and_grades() -> None:
    assert rel_luminance("#000000") == 0.0
    assert rel_luminance("#ffffff") == 1.0
    assert contrast_ratio("#000000", "#ffffff") == 21.0
    assert grade_contrast(7.0) == "AAA"
    assert grade_contrast(4.5) == "AA"
    assert grade_contrast(3.1) == "AA_LARGE"
    assert grade_contrast(2.9) == "FAIL"


def test_apca_polarity_and_grades() -> None:
    bow = apca_contrast("#000000", "#ffffff")
    wob = apca_contrast("#ffffff", "#000000")
    assert bow > 95.0
    assert wob < -95.0
    assert apca_contrast("#808080", "#808080") == 0.0
    assert apca_contrast("#757575", "#7e7e7e") == 0.0
    assert apca_contrast("#7e7e7e", "#757575") == 0.0
    assert grade_apca(95.0) == "Lc90_BODY_PREF"
    assert grade_apca(-76.0) == "Lc75_BODY"
    assert grade_apca(62.0) == "Lc60_CONTENT"
    assert grade_apca(-48.0) == "Lc45_LARGE"
    assert grade_apca(33.0) == "Lc30_SPOT"
    assert grade_apca(10.0) == "FAIL"


def test_audit_palette_full(obsidian_tokens: dict[str, str]) -> None:
    rep = audit_palette_full(obsidian_tokens, min_ratio=4.5)
    assert rep.total_pairs == len(obsidian_tokens) * (len(obsidian_tokens) - 1)
    assert rep.passing_pairs > 0
    assert rep.aaa_pairs > 0
    assert rep.apca_readable_pairs > 0


def test_remediate_oklch_paths() -> None:
    already = remediate_oklch("#f6f1e7", "#06090e", target_wcag=4.5)
    assert already.achieved and already.strategy == "already_compliant"

    dark_fix = remediate_oklch("#444444", "#06090e", target_wcag=4.5, target_apca=60.0)
    assert dark_fix.achieved and dark_fix.wcag_after >= 4.5 and abs(dark_fix.apca_after) >= 60.0

    light_fix = remediate_oklch("#cccccc", "#f6f3ee", target_wcag=7.0, target_apca=75.0)
    assert light_fix.achieved and light_fix.wcag_after >= 7.0

    # Chroma relaxation branch: vivid saturated accent on dark midtone requires desaturation.
    relax = remediate_oklch("#ff2a6d", "#2c2f36", target_wcag=9.0, target_apca=85.0, lock_chroma=False)
    assert relax.wcag_after >= 4.5

    # Physically impossible AAA target on midtone #757575 must return achieved=False cleanly.
    impossible = remediate_oklch("#884422", "#757575", target_wcag=7.0, lock_chroma=True)
    assert not impossible.achieved
    assert impossible.strategy == "constrained_unachieved"

    assert contrast_ratio(suggest_passing_fg("#333333", "#06090e", 4.5), "#06090e") >= 4.5


def test_remediate_hue_wrap() -> None:
    # Near 358deg hue wrapping exercise.
    res = remediate_oklch("#551120", "#06090e", target_wcag=7.0, lock_chroma=False)
    assert res.achieved
    assert res.delta_h <= 180.0


def test_cvd_simulation_and_audit() -> None:
    assert simulate_cvd("#ff6b35", "normal") == "#ff6b35"
    assert simulate_cvd("#ff6b35", "unknown_mode") == "#ff6b35"
    for mode in ("protanopia", "deuteranopia", "tritanopia", "achromatopsia"):
        sim = simulate_cvd("#ff6b35", mode)
        assert sim.startswith("#") and len(sim) == 7

    trap = audit_cvd_palette({"red": "#d63b2f", "green": "#3a8f49"}, min_delta_e=0.08)
    assert len(trap.collisions) >= 1
    assert trap.separation_rate < 1.0

    safe = audit_cvd_palette({"black": "#000000", "white": "#ffffff"}, min_delta_e=0.08)
    assert safe.separation_rate == 1.0
    assert safe.collisions == []
