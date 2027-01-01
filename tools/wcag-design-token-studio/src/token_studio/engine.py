"""Single-source-of-truth compatibility facade over color_science and exporters."""

from __future__ import annotations

from typing import Any

from .color_science import (
    apca_contrast,
    audit_cvd_palette,
    audit_palette_full,
    contrast_ratio,
    delta_e_oklab,
    grade_apca,
    grade_contrast,
    hex_to_oklch,
    hex_to_rgb,
    rel_luminance,
    remediate_oklch,
    rgb_to_hex,
    simulate_cvd,
    suggest_passing_fg,
)
from .exporters import export_tokens, flatten_dtcg_tokens, parse_dtcg


def audit_palette(tokens: dict[str, str], min_ratio: float = 4.5) -> dict[str, Any]:
    """Return legacy audit summary shape backed by the unified WCAG + APCA engine."""
    full = audit_palette_full(tokens, min_ratio=min_ratio)
    pairs = [
        {
            "fg": p.fg,
            "fg_hex": p.fg_hex,
            "bg": p.bg,
            "bg_hex": p.bg_hex,
            "ratio": p.wcag_ratio,
            "grade": p.wcag_grade,
            "passes_target": p.wcag_ratio >= min_ratio,
            "apca_lc": p.apca_lc,
            "apca_grade": p.apca_grade,
        }
        for p in full.pairs
    ]
    return {
        "total_pairs": full.total_pairs,
        "passing_pairs": full.passing_pairs,
        "aaa_pairs": full.aaa_pairs,
        "apca_readable_pairs": full.apca_readable_pairs,
        "min_ratio": min_ratio,
        "pairs": pairs,
    }


__all__ = [
    "apca_contrast",
    "audit_cvd_palette",
    "audit_palette",
    "audit_palette_full",
    "contrast_ratio",
    "delta_e_oklab",
    "export_tokens",
    "flatten_dtcg_tokens",
    "grade_apca",
    "grade_contrast",
    "hex_to_oklch",
    "hex_to_rgb",
    "parse_dtcg",
    "rel_luminance",
    "remediate_oklch",
    "rgb_to_hex",
    "simulate_cvd",
    "suggest_passing_fg",
]
