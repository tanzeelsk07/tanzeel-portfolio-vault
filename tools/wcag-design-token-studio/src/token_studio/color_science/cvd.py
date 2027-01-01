"""Brettel/Vienot linear-RGB CVD simulation matrices and OKLab pairwise distinguishability audit."""

from __future__ import annotations

from ..schemas import CvdAuditResponse, CvdCollisionPair, CvdMode
from .conversions import delta_e_oklab, hex_to_srgb_unit, linear_to_srgb, rgb_to_hex, srgb_to_linear

# Vienot (1999) linear-light 3x3 simulation matrices for Protanopia, Deuteranopia, Tritanopia, and Rec.709 Achromatopsia.
_CVD_MATRICES: dict[CvdMode, tuple[float, ...]] = {
    CvdMode.PROTANOPIA: (
        0.152286, 1.052583, -0.204868,
        0.114503, 0.786281, 0.099216,
        -0.003882, -0.048116, 1.051998,
    ),
    CvdMode.DEUTERANOPIA: (
        0.367322, 0.860646, -0.227968,
        0.280085, 0.672501, 0.047413,
        -0.011820, 0.042940, 0.968881,
    ),
    CvdMode.TRITANOPIA: (
        1.255528, -0.076749, -0.178779,
        -0.078411, 0.930809, 0.147602,
        0.004733, 0.691367, 0.303900,
    ),
    CvdMode.ACHROMATOPSIA: (
        0.2126, 0.7152, 0.0722,
        0.2126, 0.7152, 0.0722,
        0.2126, 0.7152, 0.0722,
    ),
}


def simulate_cvd(hex_color: str, mode: CvdMode | str) -> str:
    """Simulate how ``hex_color`` renders under a color-vision deficiency in linear RGB."""
    mode_key = mode.value.lower() if isinstance(mode, CvdMode) else mode.strip().lower()
    if mode_key == "normal":
        return hex_color.lower()
    try:
        cvd_enum = CvdMode(mode_key)
    except ValueError:
        return hex_color.lower()
    mat = _CVD_MATRICES.get(cvd_enum)
    if mat is None:
        return hex_color.lower()

    sr, sg, sb = hex_to_srgb_unit(hex_color)
    lr, lg, lb = srgb_to_linear(sr), srgb_to_linear(sg), srgb_to_linear(sb)
    sim_r = lr * mat[0] + lg * mat[1] + lb * mat[2]
    sim_g = lr * mat[3] + lg * mat[4] + lb * mat[5]
    sim_b = lr * mat[6] + lg * mat[7] + lb * mat[8]
    return rgb_to_hex(
        round(linear_to_srgb(sim_r) * 255.0),
        round(linear_to_srgb(sim_g) * 255.0),
        round(linear_to_srgb(sim_b) * 255.0),
    )


def audit_cvd_palette(tokens: dict[str, str], *, min_delta_e: float = 0.08) -> CvdAuditResponse:
    """Check pairwise OKLab perceptual separation across all 4 CVD modes."""
    modes = (CvdMode.PROTANOPIA, CvdMode.DEUTERANOPIA, CvdMode.TRITANOPIA, CvdMode.ACHROMATOPSIA)
    simulated: dict[str, dict[str, str]] = {}
    collisions: list[CvdCollisionPair] = []
    total_pairs = 0
    distinguishable = 0
    keys = list(tokens.keys())

    for mode in modes:
        sim_map = {k: simulate_cvd(v, mode) for k, v in tokens.items()}
        simulated[mode.value] = sim_map
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                ka, kb = keys[i], keys[j]
                sa, sb = sim_map[ka], sim_map[kb]
                de = delta_e_oklab(sa, sb)
                total_pairs += 1
                if de >= min_delta_e:
                    distinguishable += 1
                else:
                    collisions.append(
                        CvdCollisionPair(
                            mode=mode,
                            token_a=ka,
                            token_b=kb,
                            sim_a=sa,
                            sim_b=sb,
                            delta_e=de,
                        )
                    )

    rate = round(distinguishable / max(1, total_pairs), 4)
    return CvdAuditResponse(
        simulated=simulated,
        total_mode_pairs=total_pairs,
        distinguishable_pairs=distinguishable,
        separation_rate=rate,
        collisions=collisions,
    )
