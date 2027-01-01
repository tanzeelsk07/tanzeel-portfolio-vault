"""OKLCH perceptual auto-remediation via lightness binary search preserving hue and chroma."""

from __future__ import annotations

from ..schemas import RemediationResult
from .apca import apca_contrast
from .conversions import hex_to_oklch, oklch_to_hex
from .wcag import contrast_ratio, rel_luminance


def _meets_targets(fg: str, bg: str, target_wcag: float, target_apca: float | None) -> bool:
    if contrast_ratio(fg, bg) < target_wcag:
        return False
    return not (target_apca is not None and abs(apca_contrast(fg, bg)) < target_apca)


def _search_direction(
    start_l: float,
    end_l: float,
    c: float,
    h: float,
    bg_hex: str,
    target_wcag: float,
    target_apca: float | None,
    *,
    preserve_hue: bool = True,
) -> str | None:
    edge_hex = oklch_to_hex(end_l, c, h, preserve_hue=preserve_hue)
    if not _meets_targets(edge_hex, bg_hex, target_wcag, target_apca):
        return None
    lo, hi = 0.0, 1.0
    best = edge_hex
    for _ in range(18):
        mid = (lo + hi) * 0.5
        cand_l = start_l + (end_l - start_l) * mid
        cand_hex = oklch_to_hex(cand_l, c, h, preserve_hue=preserve_hue)
        if _meets_targets(cand_hex, bg_hex, target_wcag, target_apca):
            best = cand_hex
            hi = mid
        else:
            lo = mid
    return best


def remediate_oklch(
    fg_hex: str,
    bg_hex: str,
    *,
    target_wcag: float = 4.5,
    target_apca: float | None = None,
    lock_chroma: bool = False,
) -> RemediationResult:
    """Find the closest accessible foreground hex in OKLCH space."""
    wcag_before = contrast_ratio(fg_hex, bg_hex)
    apca_before = apca_contrast(fg_hex, bg_hex)
    l0, c0, h0 = hex_to_oklch(fg_hex)

    if _meets_targets(fg_hex, bg_hex, target_wcag, target_apca):
        return RemediationResult(
            fg_before=fg_hex.lower(),
            fg_after=fg_hex.lower(),
            bg_hex=bg_hex.lower(),
            target_wcag=target_wcag,
            target_apca=target_apca,
            wcag_before=wcag_before,
            wcag_after=wcag_before,
            apca_before=apca_before,
            apca_after=apca_before,
            delta_l=0.0,
            delta_c=0.0,
            delta_h=0.0,
            achieved=True,
            strategy="already_compliant",
        )

    prefer_lighten = rel_luminance(bg_hex) < 0.35
    directions = ((1.0, "oklch_lighten"), (0.0, "oklch_darken")) if prefer_lighten else ((0.0, "oklch_darken"), (1.0, "oklch_lighten"))

    chosen_hex: str | None = None
    strategy = "constrained_unachieved"

    # Attempt 1: binary search lightness keeping hue & chroma (strict hue/chroma preservation).
    for end_l, label in directions:
        cand = _search_direction(l0, end_l, c0, h0, bg_hex, target_wcag, target_apca, preserve_hue=True)
        if cand is not None:
            chosen_hex = cand
            strategy = label
            break

    # Attempt 2: if allowed (not lock_chroma), reduce chroma toward neutral to reach high AAA/APCA targets.
    if chosen_hex is None and not lock_chroma:
        for c_scale in (0.7, 0.4, 0.15, 0.0):
            for end_l, label in directions:
                cand = _search_direction(l0, end_l, c0 * c_scale, h0, bg_hex, target_wcag, target_apca, preserve_hue=True)
                if cand is not None:
                    chosen_hex = cand
                    strategy = f"{label}_chroma_relaxed"
                    break
            if chosen_hex is not None:
                break

    if chosen_hex is None:
        # Return closest feasible shade along preferred direction even under strict chroma lock.
        fallback_end = directions[0][0]
        chosen_hex = oklch_to_hex(fallback_end, c0, h0, preserve_hue=True)
        achieved = False
    else:
        achieved = True

    l1, c1, h1 = hex_to_oklch(chosen_hex)
    dh = abs(h1 - h0)
    if dh > 180.0:
        dh = 360.0 - dh

    return RemediationResult(
        fg_before=fg_hex.lower(),
        fg_after=chosen_hex.lower(),
        bg_hex=bg_hex.lower(),
        target_wcag=target_wcag,
        target_apca=target_apca,
        wcag_before=wcag_before,
        wcag_after=contrast_ratio(chosen_hex, bg_hex),
        apca_before=apca_before,
        apca_after=apca_contrast(chosen_hex, bg_hex),
        delta_l=round(l1 - l0, 4),
        delta_c=round(c1 - c0, 4),
        delta_h=round(dh, 2),
        achieved=achieved,
        strategy=strategy,
    )


def suggest_passing_fg(fg: str, bg: str, target: float = 4.5) -> str:
    """Backward-compatible wrapper returning only the remediated hex string."""
    return remediate_oklch(fg, bg, target_wcag=target).fg_after
