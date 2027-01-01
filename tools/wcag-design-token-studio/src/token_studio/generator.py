"""Deterministic synthetic multi-brand web, dark-mode, game-HUD, CVD, and UX benchmark generator."""

from __future__ import annotations

import random
from typing import Any

from .color_science.conversions import oklch_to_hex

_BRAND_FAMILIES = (
    "obsidian_forge",
    "editorial_newsroom",
    "fintech_ledger",
    "tactical_hud",
    "companion_mobile",
    "telemetry_console",
    "commerce_storefront",
    "accessibility_high_contrast",
)

_CATEGORIES = (
    "web_light_remediable",
    "web_dark_remediable",
    "game_hud_remediable",
    "constrained_midtone_aaa",
    "constrained_chroma_lock",
    "already_compliant",
)

_HUD_SURFACES = (
    ("abyss_slate", "#06090e"),
    ("panel_navy", "#0c131d"),
    ("elevated_slate", "#16202e"),
    ("paper_light", "#f6f3ee"),
    ("card_ivory", "#ffffff"),
    ("warm_stone", "#e5dfd5"),
    ("mid_graphite", "#6c737f"),
    ("mid_bronze", "#867056"),
)

_UX_ARCHETYPES = (
    ("boss_hud_bar", "Combat HUD", 48.0, 48.0, "web"),
    ("relic_slot_btn", "Inventory Grid", 52.0, 52.0, "web"),
    ("skill_tree_node", "Skill Graph", 44.0, 44.0, "web"),
    ("error_modal_retry", "Diegetic Error Modal", 120.0, 46.0, "web"),
    ("command_deck_run", "Pipeline Console", 96.0, 44.0, "web"),
    ("companion_loadout_tab", "Mobile Companion", 56.0, 50.0, "mobile"),
    ("cvd_filter_toggle", "CVD Preview Bar", 48.0, 44.0, "web"),
    ("focus_menu_cta", "Gamepad Settings Menu", 180.0, 48.0, "web"),
    ("radial_slot_north", "Radial Ability Wheel", 56.0, 56.0, "web"),
    ("refund_status_expand", "Refund Timeline", 140.0, 48.0, "mobile"),
    ("audio_slider_thumb", "Audio Settings Shell", 36.0, 36.0, "web"),
    ("minimap_pin_tap", "Sightline Map Overlay", 32.0, 32.0, "mobile"),
)


def generate_remediation_cases(count: int, *, seed: int = 202705) -> list[dict[str, Any]]:
    """Generate deterministic foreground/background pairs spanning easy, midtone, and chroma-locked cases."""
    rng = random.Random(seed)
    cases: list[dict[str, Any]] = []

    for idx in range(count):
        category = _CATEGORIES[idx % len(_CATEGORIES)]
        brand = _BRAND_FAMILIES[idx % len(_BRAND_FAMILIES)]
        hue = round(rng.uniform(0.0, 359.9), 2)

        if category == "web_light_remediable":
            bg_hex = rng.choice(["#ffffff", "#f6f3ee", "#edf2f7"])
            fg_hex = oklch_to_hex(rng.uniform(0.55, 0.85), rng.uniform(0.04, 0.16), hue)
            target_wcag = 4.5
            target_apca = 60.0
            lock_chroma = False
        elif category == "web_dark_remediable":
            bg_hex = rng.choice(["#06090e", "#0c131d", "#141c27"])
            fg_hex = oklch_to_hex(rng.uniform(0.22, 0.52), rng.uniform(0.04, 0.17), hue)
            target_wcag = 4.5
            target_apca = 60.0
            lock_chroma = False
        elif category == "game_hud_remediable":
            bg_hex = rng.choice(["#0a0f16", "#111a27", "#1a1f29"])
            fg_hex = oklch_to_hex(rng.uniform(0.32, 0.62), rng.uniform(0.08, 0.21), hue)
            target_wcag = 4.5
            target_apca = 55.0
            lock_chroma = False
        elif category == "constrained_midtone_aaa":
            # Midtone backgrounds physically cap max attainable WCAG contrast near ~5.2:1.
            bg_hex = rng.choice(["#6c737f", "#757575", "#867056", "#5d6f7a"])
            fg_hex = oklch_to_hex(rng.uniform(0.38, 0.72), rng.uniform(0.05, 0.18), hue)
            target_wcag = 7.0
            target_apca = 75.0
            lock_chroma = False
        elif category == "constrained_chroma_lock":
            # High chroma locked against dark or light surfaces tests gamut/luminance boundary limits.
            bg_hex = rng.choice(["#0c131d", "#6c737f", "#1e293b", "#e5dfd5"])
            fg_hex = oklch_to_hex(rng.uniform(0.45, 0.68), rng.uniform(0.16, 0.28), hue)
            target_wcag = rng.choice([7.0, 9.0, 12.0])
            target_apca = rng.choice([75.0, 90.0])
            lock_chroma = True
        else:
            # Already compliant high-contrast pair.
            bg_hex = rng.choice(["#06090e", "#f6f3ee"])
            fg_hex = "#f6f1e7" if bg_hex == "#06090e" else "#101620"
            target_wcag = 4.5
            target_apca = 60.0
            lock_chroma = False

        cases.append(
            {
                "case_id": f"pair-{idx + 1:06d}",
                "brand": brand,
                "category": category,
                "fg_hex": fg_hex,
                "bg_hex": bg_hex,
                "target_wcag": target_wcag,
                "target_apca": target_apca,
                "lock_chroma": lock_chroma,
                "hue_deg": hue,
            }
        )
    return cases


def generate_cvd_palette_cases(count: int, *, seed: int = 202706) -> list[dict[str, Any]]:
    """Generate status/HUD palettes containing both classic collision traps and safe separations."""
    rng = random.Random(seed)
    palettes: list[dict[str, Any]] = []
    for idx in range(count):
        kind = "collision_trap" if idx % 3 != 0 else "cvd_safe"
        if kind == "collision_trap":
            tokens = {
                "danger": oklch_to_hex(rng.uniform(0.55, 0.63), rng.uniform(0.16, 0.22), rng.uniform(22.0, 32.0)),
                "success": oklch_to_hex(rng.uniform(0.55, 0.63), rng.uniform(0.15, 0.21), rng.uniform(135.0, 148.0)),
                "warning": oklch_to_hex(rng.uniform(0.68, 0.78), rng.uniform(0.14, 0.20), rng.uniform(75.0, 92.0)),
                "info": oklch_to_hex(rng.uniform(0.62, 0.70), rng.uniform(0.12, 0.18), rng.uniform(210.0, 240.0)),
            }
        else:
            # Okabe-Ito-inspired luminance & hue-separated status colors.
            tokens = {
                "danger": oklch_to_hex(rng.uniform(0.56, 0.62), rng.uniform(0.16, 0.20), rng.uniform(28.0, 38.0)),
                "success": oklch_to_hex(rng.uniform(0.76, 0.83), rng.uniform(0.12, 0.15), rng.uniform(190.0, 205.0)),
                "warning": oklch_to_hex(rng.uniform(0.84, 0.90), rng.uniform(0.13, 0.16), rng.uniform(86.0, 96.0)),
                "info": oklch_to_hex(rng.uniform(0.38, 0.45), rng.uniform(0.11, 0.15), rng.uniform(245.0, 260.0)),
            }
        palettes.append(
            {
                "palette_id": f"cvd-{idx + 1:05d}",
                "kind": kind,
                "min_delta_e": 0.08,
                "tokens": tokens,
            }
        )
    return palettes


def generate_ux_audit_cases(count: int, *, seed: int = 202707) -> list[dict[str, Any]]:
    """Generate UX component accessibility audit payloads derived from real web/game-UI patterns."""
    rng = random.Random(seed)
    cases: list[dict[str, Any]] = []
    for idx in range(count):
        ctrl_id, label, w, h, platform = _UX_ARCHETYPES[idx % len(_UX_ARCHETYPES)]
        inject_fail = idx % 4 == 1
        surface_name, bg = rng.choice(_HUD_SURFACES[:5])
        ring_fg = "#1c2430" if (inject_fail and bg.startswith("#0")) else ("#5ce1e6" if bg.startswith("#0") else "#0b57d0")
        cases.append(
            {
                "audit_id": f"ux-{idx + 1:05d}",
                "component": label,
                "surface": surface_name,
                "focus_ring_fg": ring_fg,
                "focus_ring_bg": bg,
                "focus_outline_px": 1.0 if inject_fail else 2.0,
                "focus_items": [
                    {
                        "item_id": f"{ctrl_id}_primary",
                        "tab_index": 2 if (inject_fail and idx % 8 == 1) else 0,
                        "has_aria_label": not (inject_fail and idx % 8 == 5),
                        "traps_focus": bool(inject_fail and idx % 12 == 1),
                    }
                ],
                "touch_targets": [
                    {
                        "control_id": ctrl_id,
                        "width_px": w,
                        "height_px": h,
                        "platform": platform,
                    }
                ],
                "typography": {
                    "base_px": 12.0 if (inject_fail and idx % 12 == 5) else 16.0,
                    "scale_ratio": 1.25,
                    "body_line_height": 1.5,
                    "clamp_expression": "clamp(1rem, 0.9rem + 0.5vw, 1.25rem)",
                },
                "motions": [
                    {
                        "effect_id": f"{ctrl_id}_pulse",
                        "duration_ms": 180 if not inject_fail else 1450,
                        "flashes_per_sec": 4.0 if (inject_fail and idx % 16 == 1) else 0.0,
                        "respects_reduced_motion": not inject_fail,
                    }
                ],
            }
        )
    return cases
