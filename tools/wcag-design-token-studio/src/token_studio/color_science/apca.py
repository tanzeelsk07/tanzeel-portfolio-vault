"""APCA-W3 (0.0.98G) polarity-aware perceptual contrast (Lc) algorithm."""

from __future__ import annotations

from .conversions import hex_to_rgb

# APCA-W3 0.0.98G reference constants
_MAIN_TRC = 2.4
_S_R_CO = 0.2126729
_S_G_CO = 0.7151522
_S_B_CO = 0.0721750
_NORM_BG = 0.56
_NORM_TXT = 0.57
_REV_TXT = 0.62
_REV_BG = 0.65
_BLK_THRS = 0.022
_BLK_CLMP = 1.414
_SCALE_BOW = 1.14
_SCALE_WOB = 1.14
_LO_BOW_OFFSET = 0.027
_LO_WOB_OFFSET = 0.027
_DELTA_Y_MIN = 0.0005
_LO_CLIP = 0.1


def _apca_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb(hex_color)
    y = (
        _S_R_CO * ((r / 255.0) ** _MAIN_TRC)
        + _S_G_CO * ((g / 255.0) ** _MAIN_TRC)
        + _S_B_CO * ((b / 255.0) ** _MAIN_TRC)
    )
    if y < _BLK_THRS:
        y += (_BLK_THRS - y) ** _BLK_CLMP
    return float(y)


def apca_contrast(text_hex: str, bg_hex: str) -> float:
    """Compute signed APCA Lc perceptual contrast (+ dark-on-light, - light-on-dark)."""
    txt_y = _apca_luminance(text_hex)
    bg_y = _apca_luminance(bg_hex)
    if abs(bg_y - txt_y) < _DELTA_Y_MIN:
        return 0.0

    if bg_y > txt_y:
        sapc = ((bg_y ** _NORM_BG) - (txt_y ** _NORM_TXT)) * _SCALE_BOW
        if sapc < _LO_CLIP:
            return 0.0
        return round(float((sapc - _LO_BOW_OFFSET) * 100.0), 1)

    sapc = ((bg_y ** _REV_BG) - (txt_y ** _REV_TXT)) * _SCALE_WOB
    if sapc > -_LO_CLIP:
        return 0.0
    return round(float((sapc + _LO_WOB_OFFSET) * 100.0), 1)


def grade_apca(lc: float) -> str:
    mag = abs(lc)
    if mag >= 90.0:
        return "Lc90_BODY_PREF"
    if mag >= 75.0:
        return "Lc75_BODY"
    if mag >= 60.0:
        return "Lc60_CONTENT"
    if mag >= 45.0:
        return "Lc45_LARGE"
    if mag >= 30.0:
        return "Lc30_SPOT"
    return "FAIL"
