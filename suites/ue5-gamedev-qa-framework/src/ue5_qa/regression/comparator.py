"""CI gate comparator between baseline and candidate UE5 telemetry reports."""

from __future__ import annotations

from ue5_qa.schemas import (
    GateStatus,
    MetricDelta,
    RegressionReport,
    RegressionThresholds,
    TelemetryReport,
)


def _pct_change(baseline: float, candidate: float) -> float:
    if baseline == 0.0:
        return 0.0 if candidate == 0.0 else 100.0
    return ((candidate - baseline) / abs(baseline)) * 100.0


def _merge_gate(current: GateStatus, nxt: GateStatus) -> GateStatus:
    rank: dict[GateStatus, int] = {"PASS": 0, "WARN": 1, "FAIL": 2}
    return nxt if rank[nxt] > rank[current] else current


def compare_builds(
    baseline: TelemetryReport,
    candidate: TelemetryReport,
    thresholds: RegressionThresholds | None = None,
) -> RegressionReport:
    """Compare baseline vs candidate telemetry traces and return an explainable CI gate."""
    cfg = thresholds or RegressionThresholds()
    deltas: list[MetricDelta] = []
    reasons: list[str] = []
    gate: GateStatus = "PASS"

    def add_higher_is_worse(
        metric: str,
        b_val: float,
        c_val: float,
        warn_pct: float,
        fail_pct: float,
        unit: str,
    ) -> None:
        nonlocal gate
        diff = c_val - b_val
        pct = _pct_change(b_val, c_val)
        status: GateStatus = "PASS"
        reason = f"{metric} changed by {diff:+.2f}{unit} ({pct:+.1f}%)."
        if pct > fail_pct and diff > 0.0:
            status = "FAIL"
            reason = f"{metric} regressed by +{pct:.1f}% ({b_val:.2f}{unit} -> {c_val:.2f}{unit}, limit {fail_pct:.1f}%)."
        elif pct > warn_pct and diff > 0.0:
            status = "WARN"
            reason = f"{metric} drifted by +{pct:.1f}% ({b_val:.2f}{unit} -> {c_val:.2f}{unit}, warn {warn_pct:.1f}%)."
        gate = _merge_gate(gate, status)
        if status != "PASS":
            reasons.append(reason)
        deltas.append(
            MetricDelta(
                metric=metric,
                baseline=round(b_val, 3),
                candidate=round(c_val, 3),
                delta=round(diff, 3),
                delta_pct=round(pct, 2),
                status=status,
                reason=reason,
            )
        )

    def add_lower_is_worse(
        metric: str,
        b_val: float,
        c_val: float,
        warn_drop_pct: float,
        fail_drop_pct: float,
        unit: str,
    ) -> None:
        nonlocal gate
        diff = c_val - b_val
        pct = _pct_change(b_val, c_val)
        drop_pct = -pct
        status: GateStatus = "PASS"
        reason = f"{metric} changed by {diff:+.2f}{unit} ({pct:+.1f}%)."
        if drop_pct > fail_drop_pct and diff < 0.0:
            status = "FAIL"
            reason = f"{metric} dropped by {drop_pct:.1f}% ({b_val:.2f}{unit} -> {c_val:.2f}{unit}, limit {fail_drop_pct:.1f}%)."
        elif drop_pct > warn_drop_pct and diff < 0.0:
            status = "WARN"
            reason = f"{metric} softened by {drop_pct:.1f}% ({b_val:.2f}{unit} -> {c_val:.2f}{unit}, warn {warn_drop_pct:.1f}%)."
        gate = _merge_gate(gate, status)
        if status != "PASS":
            reasons.append(reason)
        deltas.append(
            MetricDelta(
                metric=metric,
                baseline=round(b_val, 3),
                candidate=round(c_val, 3),
                delta=round(diff, 3),
                delta_pct=round(pct, 2),
                status=status,
                reason=reason,
            )
        )

    add_higher_is_worse("p95_frame_time_ms", baseline.p95_frame_time_ms, candidate.p95_frame_time_ms, cfg.p95_warn_pct, cfg.p95_fail_pct, " ms")
    add_higher_is_worse("p99_frame_time_ms", baseline.p99_frame_time_ms, candidate.p99_frame_time_ms, cfg.p95_warn_pct, cfg.p99_fail_pct, " ms")
    add_lower_is_worse("low_1_pct_fps", baseline.low_1_pct_fps, candidate.low_1_pct_fps, cfg.low_1_fps_drop_warn_pct, cfg.low_1_fps_drop_fail_pct, " FPS")
    add_higher_is_worse("peak_memory_mb", baseline.peak_memory_mb, candidate.peak_memory_mb, cfg.memory_warn_pct, cfg.memory_fail_pct, " MB")

    hitch_diff = candidate.hitch_count - baseline.hitch_count
    hitch_status: GateStatus = "PASS"
    if hitch_diff >= cfg.hitch_delta_fail and hitch_diff > 0:
        hitch_status = "FAIL"
        reason = f"hitch_count increased by +{hitch_diff} ({baseline.hitch_count} -> {candidate.hitch_count}, limit < {cfg.hitch_delta_fail})."
    elif hitch_diff > 0:
        hitch_status = "WARN"
        reason = f"hitch_count ticked up by +{hitch_diff} ({baseline.hitch_count} -> {candidate.hitch_count})."
    else:
        reason = f"hitch_count delta is {hitch_diff:+d} ({baseline.hitch_count} -> {candidate.hitch_count})."
    gate = _merge_gate(gate, hitch_status)
    if hitch_status != "PASS":
        reasons.append(reason)
    deltas.append(
        MetricDelta(
            metric="hitch_count",
            baseline=float(baseline.hitch_count),
            candidate=float(candidate.hitch_count),
            delta=float(hitch_diff),
            delta_pct=round(_pct_change(float(baseline.hitch_count), float(candidate.hitch_count)), 2),
            status=hitch_status,
            reason=reason,
        )
    )

    od_diff = candidate.max_overdraw_ratio - baseline.max_overdraw_ratio
    od_status: GateStatus = "PASS"
    if od_diff > cfg.overdraw_fail_delta:
        od_status = "FAIL"
        reason = f"max_overdraw_ratio jumped by +{od_diff:.2f}x ({baseline.max_overdraw_ratio:.2f}x -> {candidate.max_overdraw_ratio:.2f}x)."
    else:
        reason = f"max_overdraw_ratio delta is {od_diff:+.2f}x."
    gate = _merge_gate(gate, od_status)
    if od_status != "PASS":
        reasons.append(reason)
    deltas.append(
        MetricDelta(
            metric="max_overdraw_ratio",
            baseline=baseline.max_overdraw_ratio,
            candidate=candidate.max_overdraw_ratio,
            delta=round(od_diff, 3),
            delta_pct=round(_pct_change(baseline.max_overdraw_ratio, candidate.max_overdraw_ratio), 2),
            status=od_status,
            reason=reason,
        )
    )

    if gate == "PASS":
        summary = f"CI PASS: {candidate.build_id} stays inside regression budgets vs {baseline.build_id}."
    elif gate == "WARN":
        summary = f"CI WARN: {candidate.build_id} has {len(reasons)} soft drift warning(s) vs {baseline.build_id}."
    else:
        summary = f"CI FAIL: {candidate.build_id} triggered {len(reasons)} regression breach(es) vs {baseline.build_id}."

    return RegressionReport(
        baseline_build_id=baseline.build_id,
        candidate_build_id=candidate.build_id,
        gate=gate,
        summary=summary,
        deltas=deltas,
        reasons=reasons,
        baseline_report=baseline,
        candidate_report=candidate,
    )
