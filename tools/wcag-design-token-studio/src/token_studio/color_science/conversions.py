"""Exact sRGB <-> Linear RGB <-> OKLab <-> OKLCH color-space transforms with gamut mapping."""

from __future__ import annotations

import math
import re

from ..exceptions import InvalidColorError

_HEX6_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")
_HEX3_RE = re.compile(r"^#?([0-9a-fA-F]{3})$")


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Parse a 3- or 6-digit hex color string into 8-bit RGB channels."""
    raw = hex_color.strip()
    m6 = _HEX6_RE.match(raw)
    if m6:
        h = m6.group(1)
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    m3 = _HEX3_RE.match(raw)
    if m3:
        h = m3.group(1)
        return int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16)
    raise InvalidColorError(f"Expected 3- or 6-digit hex color, got {hex_color!r}")


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, int(r))):02x}{max(0, min(255, int(g))):02x}{max(0, min(255, int(b))):02x}"


def hex_to_srgb_unit(hex_color: str) -> tuple[float, float, float]:
    r, g, b = hex_to_rgb(hex_color)
    return r / 255.0, g / 255.0, b / 255.0


def srgb_to_linear(c: float) -> float:
    """Convert gamma-encoded sRGB channel [0..1] to linear light."""
    v = max(0.0, min(1.0, c))
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    """Convert linear-light channel to gamma-encoded sRGB [0..1] (clamped)."""
    v = max(0.0, min(1.0, c))
    return 12.92 * v if v <= 0.0031308 else 1.055 * (v ** (1.0 / 2.4)) - 0.055


def _cbrt(x: float) -> float:
    return math.copysign(abs(x) ** (1.0 / 3.0), x)


def linear_to_oklab(r: float, g: float, b: float) -> tuple[float, float, float]:
    """Bjorn Ottosson linear sRGB -> OKLab transform."""
    l_ = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m_ = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s_ = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_c, m_c, s_c = _cbrt(l_), _cbrt(m_), _cbrt(s_)
    cap_l = 0.2104542553 * l_c + 0.7936177850 * m_c - 0.0040720468 * s_c
    a = 1.9779984951 * l_c - 2.4285922050 * m_c + 0.4505937099 * s_c
    b_out = 0.0259040371 * l_c + 0.7827717662 * m_c - 0.8086757660 * s_c
    return cap_l, a, b_out


def oklab_to_linear(cap_l: float, a: float, b_in: float) -> tuple[float, float, float]:
    """Bjorn Ottosson OKLab -> linear sRGB transform (may be out of gamut)."""
    l_c = cap_l + 0.3963377774 * a + 0.2158037573 * b_in
    m_c = cap_l - 0.1055613458 * a - 0.0638541728 * b_in
    s_c = cap_l - 0.0894841775 * a - 1.2914855480 * b_in

    l_ = l_c * l_c * l_c
    m_ = m_c * m_c * m_c
    s_ = s_c * s_c * s_c

    r = +4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_
    g = -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_
    b = -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_
    return r, g, b


def oklab_to_oklch(cap_l: float, a: float, b: float) -> tuple[float, float, float]:
    c = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a)) % 360.0
    if c < 1e-6:
        h = 0.0
    return cap_l, c, h


def oklch_to_oklab(cap_l: float, c: float, h_deg: float) -> tuple[float, float, float]:
    rad = math.radians(h_deg)
    return cap_l, c * math.cos(rad), c * math.sin(rad)


def is_in_srgb_gamut(r: float, g: float, b: float, *, eps: float = 1e-4) -> bool:
    return -eps <= r <= 1.0 + eps and -eps <= g <= 1.0 + eps and -eps <= b <= 1.0 + eps


def hex_to_oklch(hex_color: str) -> tuple[float, float, float]:
    sr, sg, sb = hex_to_srgb_unit(hex_color)
    lr, lg, lb = srgb_to_linear(sr), srgb_to_linear(sg), srgb_to_linear(sb)
    return oklab_to_oklch(*linear_to_oklab(lr, lg, lb))


def oklch_to_hex(cap_l: float, c: float, h_deg: float, *, preserve_hue: bool = True) -> str:
    """Convert OKLCH to hex, binary-searching chroma down into sRGB gamut when clipped."""
    clamped_l = max(0.0, min(1.0, cap_l))
    clamped_c = max(0.0, c)
    a, b = oklab_to_oklch_ab(clamped_l, clamped_c, h_deg)
    lr, lg, lb = oklab_to_linear(clamped_l, a, b)

    if preserve_hue and not is_in_srgb_gamut(lr, lg, lb):
        lo, hi = 0.0, clamped_c
        for _ in range(16):
            mid = (lo + hi) * 0.5
            ma, mb = oklab_to_oklch_ab(clamped_l, mid, h_deg)
            mlr, mlg, mlb = oklab_to_linear(clamped_l, ma, mb)
            if is_in_srgb_gamut(mlr, mlg, mlb):
                lo = mid
            else:
                hi = mid
        fa, fb = oklab_to_oklch_ab(clamped_l, lo, h_deg)
        lr, lg, lb = oklab_to_linear(clamped_l, fa, fb)

    return rgb_to_hex(
        round(linear_to_srgb(lr) * 255.0),
        round(linear_to_srgb(lg) * 255.0),
        round(linear_to_srgb(lb) * 255.0),
    )


def oklab_to_oklch_ab(cap_l: float, c: float, h_deg: float) -> tuple[float, float]:
    _l, a, b = oklch_to_oklab(cap_l, c, h_deg)
    return a, b


def delta_e_oklab(hex_a: str, hex_b: str) -> float:
    """Euclidean perceptual distance in OKLab space (~0.0 = identical, ~0.08 = clearly distinct)."""
    sr1, sg1, sb1 = hex_to_srgb_unit(hex_a)
    sr2, sg2, sb2 = hex_to_srgb_unit(hex_b)
    l1, a1, b1 = linear_to_oklab(srgb_to_linear(sr1), srgb_to_linear(sg1), srgb_to_linear(sb1))
    l2, a2, b2 = linear_to_oklab(srgb_to_linear(sr2), srgb_to_linear(sg2), srgb_to_linear(sb2))
    return round(math.sqrt((l1 - l2) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2), 4)
