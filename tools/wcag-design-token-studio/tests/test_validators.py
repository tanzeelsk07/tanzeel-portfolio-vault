"""Unit tests for UX accessibility validators covering focus rings, targets, typography, and motion."""

from __future__ import annotations

from token_studio.schemas import (
    FocusItemSpec,
    MotionSpec,
    TouchTargetSpec,
    TypographySpec,
    UxAuditRequest,
)
from token_studio.validators import audit_ux_components


def test_ux_audit_clean_spec_passes() -> None:
    req = UxAuditRequest(
        focus_ring_fg="#5ce1e6",
        focus_ring_bg="#06090e",
        focus_outline_px=2.0,
        focus_items=[FocusItemSpec(item_id="radial_n", tab_index=0, has_aria_label=True, traps_focus=False)],
        touch_targets=[
            TouchTargetSpec(control_id="btn_web", width_px=44, height_px=44, platform="web"),
            TouchTargetSpec(control_id="btn_mob", width_px=48, height_px=48, platform="mobile"),
        ],
        typography=TypographySpec(
            base_px=16.0,
            scale_ratio=1.25,
            body_line_height=1.5,
            clamp_expression="clamp(1rem, 0.9rem + 0.5vw, 1.25rem)",
        ),
        motions=[MotionSpec(effect_id="hud_fade", duration_ms=220, flashes_per_sec=0.0, respects_reduced_motion=True)],
    )
    resp = audit_ux_components(req)
    assert resp.passed
    assert resp.failures == 0
    assert resp.warnings == 0
    assert resp.focus_ring_ratio >= 3.0


def test_ux_audit_flags_all_violation_classes() -> None:
    req = UxAuditRequest(
        focus_ring_fg="#1b2230",
        focus_ring_bg="#0c131d",
        focus_outline_px=1.0,
        focus_items=[FocusItemSpec(item_id="bad_menu", tab_index=3, has_aria_label=False, traps_focus=True)],
        touch_targets=[
            TouchTargetSpec(control_id="tiny_web", width_px=30, height_px=30, platform="web"),
            TouchTargetSpec(control_id="tiny_mob", width_px=44, height_px=44, platform="mobile"),
        ],
        typography=TypographySpec(
            base_px=11.0,
            scale_ratio=1.05,
            body_line_height=1.1,
            clamp_expression="invalid-clamp()",
        ),
        motions=[
            MotionSpec(effect_id="strobe_vfx", duration_ms=1600, flashes_per_sec=4.5, respects_reduced_motion=False)
        ],
    )
    resp = audit_ux_components(req)
    assert not resp.passed
    checks = {f.check for f in resp.findings}
    assert {
        "focus_ring_contrast",
        "focus_outline_width",
        "keyboard_trap",
        "aria_label",
        "tab_order",
        "touch_target",
        "typography_base",
        "typography_leading",
        "typography_scale",
        "fluid_clamp",
        "photosensitivity_flash",
        "reduced_motion",
        "motion_duration",
    }.issubset(checks)
    assert resp.failures >= 9
    assert resp.warnings >= 4
