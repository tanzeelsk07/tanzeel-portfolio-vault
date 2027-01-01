"""Color-science algorithms: sRGB/OKLab/OKLCH, WCAG 2.1, APCA Lc, remediation, and CVD simulation."""

from .apca import apca_contrast, grade_apca
from .conversions import (
    delta_e_oklab,
    hex_to_oklch,
    hex_to_rgb,
    hex_to_srgb_unit,
    is_in_srgb_gamut,
    linear_to_oklab,
    linear_to_srgb,
    oklab_to_linear,
    oklab_to_oklch,
    oklch_to_hex,
    oklch_to_oklab,
    rgb_to_hex,
    srgb_to_linear,
)
from .cvd import audit_cvd_palette, simulate_cvd
from .remediation import remediate_oklch, suggest_passing_fg
from .wcag import audit_palette_full, contrast_ratio, grade_contrast, rel_luminance

__all__ = [
    "apca_contrast",
    "audit_cvd_palette",
    "audit_palette_full",
    "contrast_ratio",
    "delta_e_oklab",
    "grade_apca",
    "grade_contrast",
    "hex_to_oklch",
    "hex_to_rgb",
    "hex_to_srgb_unit",
    "is_in_srgb_gamut",
    "linear_to_oklab",
    "linear_to_srgb",
    "oklab_to_linear",
    "oklab_to_oklch",
    "oklch_to_hex",
    "oklch_to_oklab",
    "rel_luminance",
    "remediate_oklch",
    "rgb_to_hex",
    "simulate_cvd",
    "srgb_to_linear",
    "suggest_passing_fg",
]
