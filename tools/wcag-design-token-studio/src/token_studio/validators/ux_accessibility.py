"""Accessibility validators for focus rings, tab order, touch targets, fluid typography, and motion safety."""

from __future__ import annotations

import re

from ..color_science.wcag import contrast_ratio
from ..schemas import UxAuditRequest, UxAuditResponse, UxFinding

_CLAMP_RE = re.compile(r"^clamp\(\s*[\d.]+(?:px|rem)\s*,\s*[^,]+\s*,\s*[\d.]+(?:px|rem)\s*\)$")


def audit_ux_components(req: UxAuditRequest) -> UxAuditResponse:
    """Validate focus-ring contrast, keyboard traps, touch targets, typography, and VFX motion."""
    findings: list[UxFinding] = []
    ring_ratio = contrast_ratio(req.focus_ring_fg, req.focus_ring_bg)

    if ring_ratio < 3.0:
        findings.append(
            UxFinding(
                check="focus_ring_contrast",
                severity="FAIL",
                target=f"{req.focus_ring_fg}/{req.focus_ring_bg}",
                message=f"Focus ring contrast {ring_ratio:.2f}:1 is below WCAG 2.2 non-text 3.0:1 minimum.",
            )
        )
    else:
        findings.append(
            UxFinding(
                check="focus_ring_contrast",
                severity="PASS",
                target=f"{req.focus_ring_fg}/{req.focus_ring_bg}",
                message=f"Focus ring contrast {ring_ratio:.2f}:1 meets >= 3.0:1.",
            )
        )

    if req.focus_outline_px < 2.0:
        findings.append(
            UxFinding(
                check="focus_outline_width",
                severity="FAIL",
                target="outline",
                message=f"Focus outline width {req.focus_outline_px}px is below recommended 2.0px minimum.",
            )
        )

    for item in req.focus_items:
        if item.traps_focus:
            findings.append(
                UxFinding(
                    check="keyboard_trap",
                    severity="FAIL",
                    target=item.item_id,
                    message="Control traps keyboard/controller focus without Escape exit path.",
                )
            )
        if not item.has_aria_label:
            findings.append(
                UxFinding(
                    check="aria_label",
                    severity="FAIL",
                    target=item.item_id,
                    message="Interactive menu/radial item is missing an accessible ARIA label.",
                )
            )
        if item.tab_index > 0:
            findings.append(
                UxFinding(
                    check="tab_order",
                    severity="WARN",
                    target=item.item_id,
                    message=f"Positive tabindex={item.tab_index} disrupts natural DOM/gamepad focus order.",
                )
            )

    for ctrl in req.touch_targets:
        min_dim = 48.0 if ctrl.platform == "mobile" else 44.0
        if ctrl.width_px < min_dim or ctrl.height_px < min_dim:
            findings.append(
                UxFinding(
                    check="touch_target",
                    severity="FAIL",
                    target=ctrl.control_id,
                    message=(
                        f"Target size {ctrl.width_px:.0f}x{ctrl.height_px:.0f}px is below "
                        f"{ctrl.platform} minimum {min_dim:.0f}x{min_dim:.0f}px."
                    ),
                )
            )

    if req.typography is not None:
        typo = req.typography
        if typo.base_px < 14.0:
            findings.append(
                UxFinding(
                    check="typography_base",
                    severity="FAIL",
                    target="base_px",
                    message=f"Base body size {typo.base_px}px is below 14px readability floor.",
                )
            )
        if typo.body_line_height < 1.4:
            findings.append(
                UxFinding(
                    check="typography_leading",
                    severity="WARN",
                    target="body_line_height",
                    message=f"Line height {typo.body_line_height} is tighter than WCAG 1.4+ recommendation.",
                )
            )
        if typo.scale_ratio < 1.125:
            findings.append(
                UxFinding(
                    check="typography_scale",
                    severity="WARN",
                    target="scale_ratio",
                    message=f"Optical type scale ratio {typo.scale_ratio} yields weak visual hierarchy.",
                )
            )
        if typo.clamp_expression and not _CLAMP_RE.match(typo.clamp_expression.strip()):
            findings.append(
                UxFinding(
                    check="fluid_clamp",
                    severity="FAIL",
                    target="clamp_expression",
                    message=f"Malformed fluid CSS clamp() expression: {typo.clamp_expression!r}.",
                )
            )

    for mot in req.motions:
        if mot.flashes_per_sec >= 3.0:
            findings.append(
                UxFinding(
                    check="photosensitivity_flash",
                    severity="FAIL",
                    target=mot.effect_id,
                    message=f"Flash rate {mot.flashes_per_sec:.1f} Hz violates WCAG 2.3.1 (< 3 Hz limit).",
                )
            )
        if not mot.respects_reduced_motion:
            findings.append(
                UxFinding(
                    check="reduced_motion",
                    severity="FAIL",
                    target=mot.effect_id,
                    message="Animation lacks prefers-reduced-motion fallback.",
                )
            )
        if mot.duration_ms > 1200:
            findings.append(
                UxFinding(
                    check="motion_duration",
                    severity="WARN",
                    target=mot.effect_id,
                    message=f"UI transition {mot.duration_ms}ms exceeds 1200ms responsiveness guideline.",
                )
            )

    failures = sum(1 for f in findings if f.severity == "FAIL")
    warnings = sum(1 for f in findings if f.severity == "WARN")
    return UxAuditResponse(
        passed=failures == 0,
        failures=failures,
        warnings=warnings,
        focus_ring_ratio=ring_ratio,
        findings=findings,
    )
