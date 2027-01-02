"""UEFN 100K island memory, client network bandwidth, and spatial audio-zone auditor."""

from __future__ import annotations

import math

from ue5_qa.exceptions import UefnManifestError
from ue5_qa.schemas import GateStatus, UefnAuditFinding, UefnAuditReport, UefnAuditRequest


def _elevate(current: GateStatus, candidate: GateStatus) -> GateStatus:
    order: dict[GateStatus, int] = {"PASS": 0, "WARN": 1, "FAIL": 2}
    return candidate if order[candidate] > order[current] else current


def audit_uefn_island(req: UefnAuditRequest) -> UefnAuditReport:
    """Audit UEFN memory ceiling utilization, client bandwidth, and overlapping audio voice peaks."""
    if not req.tiers:
        raise UefnManifestError("UEFN memory audit requires at least one tier entry.")
    if any(units < 0 for units in req.tiers.values()):
        raise UefnManifestError("UEFN memory tier units must be non-negative.")

    used = sum(req.tiers.values())
    headroom = req.ceiling_units - used
    utilization = used / req.ceiling_units
    tier_shares = {
        name: round((units / max(1, used)) * 100.0, 2)
        for name, units in sorted(req.tiers.items(), key=lambda kv: kv[1], reverse=True)
    }
    top_tier = max(req.tiers.items(), key=lambda kv: kv[1])[0]

    findings: list[UefnAuditFinding] = []
    gate: GateStatus = "PASS"

    if used > req.ceiling_units:
        gate = _elevate(gate, "FAIL")
        findings.append(
            UefnAuditFinding(
                category="MEMORY",
                severity="FAIL",
                message=f"Island memory {used:,} exceeds {req.ceiling_units:,} ceiling by {abs(headroom):,} units.",
            )
        )
    elif utilization >= req.warning_ratio:
        gate = _elevate(gate, "WARN")
        findings.append(
            UefnAuditFinding(
                category="MEMORY",
                severity="WARN",
                message=f"Island memory utilization ({utilization * 100:.1f}%) exceeds warning ratio {req.warning_ratio * 100:.0f}%.",
            )
        )
    else:
        findings.append(
            UefnAuditFinding(
                category="MEMORY",
                severity="PASS",
                message=f"Island memory within budget ({used:,}/{req.ceiling_units:,}, {headroom:,} headroom).",
            )
        )

    net_util = (req.network_kbps_per_client / req.network_budget_kbps) * 100.0
    if req.network_kbps_per_client > req.network_budget_kbps:
        gate = _elevate(gate, "FAIL")
        findings.append(
            UefnAuditFinding(
                category="NETWORK",
                severity="FAIL",
                message=f"Per-client bandwidth {req.network_kbps_per_client:.1f} kbps exceeds {req.network_budget_kbps:.1f} kbps budget.",
            )
        )
    elif net_util >= 85.0:
        gate = _elevate(gate, "WARN")
        findings.append(
            UefnAuditFinding(
                category="NETWORK",
                severity="WARN",
                message=f"Per-client bandwidth is at {net_util:.1f}% of budget.",
            )
        )

    overlaps: list[str] = []
    peak_voices = max((z.max_voices for z in req.audio_zones), default=0)
    # Normalized map coordinates assume a 1000-meter island span for attenuation overlap checks.
    for i, za in enumerate(req.audio_zones):
        if za.inner >= za.outer:
            gate = _elevate(gate, "FAIL")
            findings.append(
                UefnAuditFinding(
                    category="AUDIO",
                    severity="FAIL",
                    message=f"Audio zone '{za.id}' has inner radius ({za.inner}) >= outer radius ({za.outer}).",
                )
            )
        for zb in req.audio_zones[i + 1 :]:
            dist_m = math.hypot((za.x - zb.x) * 1000.0, (za.y - zb.y) * 1000.0)
            if dist_m < (za.outer + zb.outer):
                overlaps.append(f"{za.id}+{zb.id}")
                peak_voices = max(peak_voices, za.max_voices + zb.max_voices)

    if peak_voices > req.max_simultaneous_voices:
        gate = _elevate(gate, "WARN")
        findings.append(
            UefnAuditFinding(
                category="AUDIO",
                severity="WARN",
                message=(
                    f"Overlapping audio zones ({', '.join(overlaps)}) can demand {peak_voices} voices "
                    f"vs {req.max_simultaneous_voices} voice ceiling."
                ),
            )
        )

    return UefnAuditReport(
        island_id=req.island_id,
        gate=gate,
        used_units=used,
        ceiling_units=req.ceiling_units,
        headroom_units=headroom,
        utilization_pct=round(utilization * 100.0, 2),
        tier_shares_pct=tier_shares,
        top_tier=top_tier,
        network_utilization_pct=round(net_util, 2),
        audio_voice_peak=peak_voices,
        overlapping_zone_pairs=overlaps,
        findings=findings,
    )
