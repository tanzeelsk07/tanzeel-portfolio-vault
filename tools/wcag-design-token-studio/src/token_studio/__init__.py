"""wcag-design-token-studio: Color science, WCAG 2.1, APCA Lc, OKLCH remediation, CVD, and DTCG studio."""

from __future__ import annotations

__version__ = "3.0.0"

from .color_science import (
    apca_contrast,
    audit_cvd_palette,
    audit_palette_full,
    contrast_ratio,
    delta_e_oklab,
    grade_apca,
    grade_contrast,
    hex_to_oklch,
    remediate_oklch,
    simulate_cvd,
)
from .exporters import export_tokens, flatten_dtcg_tokens, parse_dtcg
from .validators import audit_ux_components

__all__ = [
    "__version__",
    "apca_contrast",
    "audit_cvd_palette",
    "audit_palette_full",
    "audit_ux_components",
    "contrast_ratio",
    "delta_e_oklab",
    "export_tokens",
    "flatten_dtcg_tokens",
    "grade_apca",
    "grade_contrast",
    "hex_to_oklch",
    "parse_dtcg",
    "remediate_oklch",
    "simulate_cvd",
]
