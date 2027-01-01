"""WCAG 2.1 relative luminance, contrast ratio, grading, and combined WCAG + APCA palette audits."""

from __future__ import annotations

from ..schemas import ContrastPairResult, PaletteAuditResponse
from .apca import apca_contrast, grade_apca
from .conversions import hex_to_srgb_unit, srgb_to_linear


def rel_luminance(hex_color: str) -> float:
    """Compute exact WCAG 2.1 relative luminance in [0.0, 1.0]."""
    sr, sg, sb = hex_to_srgb_unit(hex_color)
    return 0.2126 * srgb_to_linear(sr) + 0.7152 * srgb_to_linear(sg) + 0.0722 * srgb_to_linear(sb)


def contrast_ratio(fg: str, bg: str) -> float:
    """Compute symmetric WCAG 2.1 contrast ratio bounded in [1.0, 21.0]."""
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def grade_contrast(ratio: float) -> str:
    if ratio >= 7.0:
        return "AAA"
    if ratio >= 4.5:
        return "AA"
    if ratio >= 3.0:
        return "AA_LARGE"
    return "FAIL"


def audit_palette_full(tokens: dict[str, str], *, min_ratio: float = 4.5) -> PaletteAuditResponse:
    pairs: list[ContrastPairResult] = []
    passing = 0
    aaa_count = 0
    apca_ok = 0

    for fg_name, fg_hex in tokens.items():
        for bg_name, bg_hex in tokens.items():
            if fg_name == bg_name:
                continue
            r = contrast_ratio(fg_hex, bg_hex)
            lc = apca_contrast(fg_hex, bg_hex)
            ok = r >= min_ratio
            if ok:
                passing += 1
            if r >= 7.0:
                aaa_count += 1
            if abs(lc) >= 60.0:
                apca_ok += 1
            pairs.append(
                ContrastPairResult(
                    fg=fg_name,
                    fg_hex=fg_hex,
                    bg=bg_name,
                    bg_hex=bg_hex,
                    wcag_ratio=r,
                    wcag_grade=grade_contrast(r),
                    passes_aa=r >= 4.5,
                    passes_aaa=r >= 7.0,
                    passes_ui_non_text=r >= 3.0,
                    apca_lc=lc,
                    apca_grade=grade_apca(lc),
                )
            )
    return PaletteAuditResponse(
        total_pairs=len(pairs),
        passing_pairs=passing,
        aaa_pairs=aaa_count,
        apca_readable_pairs=apca_ok,
        min_ratio=min_ratio,
        pairs=pairs,
    )
