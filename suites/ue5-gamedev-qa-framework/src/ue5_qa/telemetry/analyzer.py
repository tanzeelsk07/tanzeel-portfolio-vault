"""Unreal Insights CSV/JSON trace parser, percentile engine, and hitch detector."""

from __future__ import annotations

import csv
import io
import json
import math
from collections import Counter

from ue5_qa.exceptions import TraceParseError
from ue5_qa.schemas import (
    BottleneckType,
    FrameSample,
    HitchEvent,
    HitchKind,
    TelemetryReport,
)

_CSV_ALIASES: dict[str, str] = {
    "frame": "frame_index",
    "frameindex": "frame_index",
    "frame_index": "frame_index",
    "frametime": "frame_time_ms",
    "frametimems": "frame_time_ms",
    "frame_time_ms": "frame_time_ms",
    "total_ms": "frame_time_ms",
    "gamethread": "game_thread_ms",
    "gamethreadms": "game_thread_ms",
    "game_thread_ms": "game_thread_ms",
    "gt_ms": "game_thread_ms",
    "renderthread": "render_thread_ms",
    "renderthreadms": "render_thread_ms",
    "render_thread_ms": "render_thread_ms",
    "rt_ms": "render_thread_ms",
    "rhi": "rhi_thread_ms",
    "rhithreadms": "rhi_thread_ms",
    "rhi_thread_ms": "rhi_thread_ms",
    "rhi_ms": "rhi_thread_ms",
    "gpu": "gpu_time_ms",
    "gputime": "gpu_time_ms",
    "gputimems": "gpu_time_ms",
    "gpu_time_ms": "gpu_time_ms",
    "gpu_ms": "gpu_time_ms",
    "drawcalls": "draw_calls",
    "draw_calls": "draw_calls",
    "niagaraparticles": "niagara_particles",
    "niagara_particles": "niagara_particles",
    "overdraw": "overdraw_ratio",
    "overdraw_ratio": "overdraw_ratio",
    "memory_mb": "memory_mb",
    "mem_mb": "memory_mb",
    "gc_pause_ms": "gc_pause_ms",
    "gc_ms": "gc_pause_ms",
    "pso_compiles": "pso_compiles",
    "net_kbps": "net_kbps",
}


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = (pct / 100.0) * (len(sorted_vals) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return sorted_vals[lo]
    weight = rank - lo
    return sorted_vals[lo] * (1.0 - weight) + sorted_vals[hi] * weight


def _low_pct_fps(sorted_desc_ms: list[float], tail_fraction: float) -> float:
    if not sorted_desc_ms:
        return 0.0
    count = max(1, math.ceil(len(sorted_desc_ms) * tail_fraction))
    tail_mean = sum(sorted_desc_ms[:count]) / count
    return round(1000.0 / max(tail_mean, 1e-6), 2)


def classify_bottleneck(frame: FrameSample, margin_ratio: float = 0.08) -> BottleneckType:
    """Classify the primary thread/GPU limiter for a single frame sample."""
    timings: list[tuple[BottleneckType, float]] = [
        ("GameThread", frame.game_thread_ms),
        ("RenderThread", frame.render_thread_ms),
        ("RHI", frame.rhi_thread_ms),
        ("GPU", frame.gpu_time_ms),
    ]
    timings.sort(key=lambda item: item[1], reverse=True)
    top_name, top_val = timings[0]
    second_val = timings[1][1]
    if top_val <= 0.0:
        return "Balanced"
    if top_val <= 8.33 and (top_val - second_val) / top_val <= 0.12:
        return "Balanced"
    if (top_val - second_val) / top_val <= margin_ratio:
        return "Mixed"
    return top_name


def parse_trace_csv(raw_csv: str) -> tuple[list[FrameSample], list[str]]:
    """Parse Unreal Insights CSV frame export with header aliasing and row tolerance."""
    text = raw_csv.strip()
    if not text:
        raise TraceParseError("CSV telemetry input is empty.")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise TraceParseError("CSV telemetry input has no header row.")

    col_map: dict[str, str] = {}
    for col in reader.fieldnames:
        norm = col.strip().lower().replace(" ", "").replace("-", "_")
        mapped = _CSV_ALIASES.get(norm)
        if mapped:
            col_map[col] = mapped

    if "frame_time_ms" not in col_map.values():
        raise TraceParseError("CSV telemetry header must include a frame_time_ms column.")

    frames: list[FrameSample] = []
    warnings: list[str] = []
    for idx, row in enumerate(reader, start=1):
        try:
            mapped_row: dict[str, float | int] = {}
            for src_key, dst_key in col_map.items():
                raw_val = (row.get(src_key) or "").strip()
                if raw_val == "":
                    continue
                if dst_key in {"frame_index", "draw_calls", "niagara_particles", "pso_compiles"}:
                    mapped_row[dst_key] = int(float(raw_val))
                else:
                    mapped_row[dst_key] = float(raw_val)
            mapped_row.setdefault("frame_index", idx - 1)
            mapped_row.setdefault("game_thread_ms", float(mapped_row["frame_time_ms"]) * 0.45)
            mapped_row.setdefault("render_thread_ms", float(mapped_row["frame_time_ms"]) * 0.30)
            mapped_row.setdefault("rhi_thread_ms", float(mapped_row["frame_time_ms"]) * 0.12)
            mapped_row.setdefault("gpu_time_ms", float(mapped_row["frame_time_ms"]) * 0.80)
            frames.append(FrameSample.model_validate(mapped_row))
        except (ValueError, KeyError) as exc:
            warnings.append(f"Row {idx} skipped: {exc}")

    if not frames:
        raise TraceParseError("No valid frame rows could be parsed from CSV telemetry.")
    return frames, warnings


def parse_trace_json(raw_json: str) -> tuple[list[FrameSample], list[str]]:
    """Parse JSON trace payloads (array of frames or object with a `frames` list)."""
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise TraceParseError(f"Invalid JSON telemetry input: {exc}") from exc

    raw_frames = data.get("frames") if isinstance(data, dict) else data
    if not isinstance(raw_frames, list) or not raw_frames:
        raise TraceParseError("JSON telemetry must be a non-empty array or contain a non-empty `frames` list.")

    frames: list[FrameSample] = []
    warnings: list[str] = []
    for idx, item in enumerate(raw_frames):
        if not isinstance(item, dict):
            warnings.append(f"Frame entry {idx} skipped: expected object.")
            continue
        payload = dict(item)
        payload.setdefault("frame_index", idx)
        try:
            frames.append(FrameSample.model_validate(payload))
        except Exception as exc:
            warnings.append(f"Frame entry {idx} skipped: {exc}")

    if not frames:
        raise TraceParseError("No valid frames could be parsed from JSON telemetry.")
    return frames, warnings


def analyze_frames(
    frames: list[FrameSample],
    *,
    build_id: str = "local-capture",
    budget_60_ms: float = 16.67,
    budget_120_ms: float = 8.33,
    hitch_multiplier: float = 1.75,
    max_draw_calls_budget: int = 2500,
    max_overdraw_budget: float = 3.5,
    parse_warnings: list[str] | None = None,
) -> TelemetryReport:
    """Compute FPS percentiles, 1%/0.1% lows, bottlenecks, and categorized hitches."""
    if not frames:
        raise TraceParseError("At least one FrameSample is required for telemetry analysis.")

    times = [f.frame_time_ms for f in frames]
    sorted_asc = sorted(times)
    sorted_desc = list(reversed(sorted_asc))
    total = len(frames)

    avg_ms = sum(times) / total
    p50_ms = _percentile(sorted_asc, 50.0)
    p95_ms = _percentile(sorted_asc, 95.0)
    p99_ms = _percentile(sorted_asc, 99.0)
    hitch_threshold = max(budget_60_ms * 1.25, p50_ms * hitch_multiplier)

    over_60 = sum(1 for t in times if t > budget_60_ms)
    over_120 = sum(1 for t in times if t > budget_120_ms)

    bottleneck_counts: Counter[BottleneckType] = Counter()
    hitches: list[HitchEvent] = []
    gc_hitches = 0
    shader_hitches = 0
    overdraw_spikes = 0

    for frame in frames:
        bneck = classify_bottleneck(frame)
        bottleneck_counts[bneck] += 1

        is_overdraw = frame.overdraw_ratio > max_overdraw_budget or frame.draw_calls > max_draw_calls_budget
        if is_overdraw:
            overdraw_spikes += 1

        kind: HitchKind | None = None
        detail = ""
        if frame.gc_pause_ms >= 8.0 and frame.frame_time_ms >= budget_60_ms:
            kind = "GC_SPIKE"
            gc_hitches += 1
            detail = f"GC pause {frame.gc_pause_ms:.1f} ms pushed frame to {frame.frame_time_ms:.2f} ms."
        elif frame.pso_compiles > 0 and frame.frame_time_ms >= budget_60_ms:
            kind = "SHADER_COMPILE"
            shader_hitches += 1
            detail = f"{frame.pso_compiles} PSO compile(s) during frame ({frame.frame_time_ms:.2f} ms)."
        elif frame.frame_time_ms >= hitch_threshold:
            if is_overdraw:
                kind = "OVERDRAW_SPIKE"
                detail = (
                    f"Overdraw {frame.overdraw_ratio:.2f}x / {frame.draw_calls} draw calls "
                    f"exceeded budget ({frame.frame_time_ms:.2f} ms)."
                )
            else:
                kind = "FRAME_HITCH"
                detail = f"Frame spike {frame.frame_time_ms:.2f} ms exceeded {hitch_threshold:.2f} ms threshold."

        if kind is not None:
            hitches.append(
                HitchEvent(
                    frame_index=frame.frame_index,
                    frame_time_ms=round(frame.frame_time_ms, 3),
                    kind=kind,
                    dominant_thread=bneck,
                    detail=detail,
                )
            )

    breakdown: dict[BottleneckType, int] = {
        "GameThread": bottleneck_counts.get("GameThread", 0),
        "RenderThread": bottleneck_counts.get("RenderThread", 0),
        "RHI": bottleneck_counts.get("RHI", 0),
        "GPU": bottleneck_counts.get("GPU", 0),
        "Mixed": bottleneck_counts.get("Mixed", 0),
        "Balanced": bottleneck_counts.get("Balanced", 0),
    }
    dominant_bottleneck = max(breakdown.items(), key=lambda item: item[1])[0]

    return TelemetryReport(
        build_id=build_id,
        frame_count=total,
        avg_frame_time_ms=round(avg_ms, 3),
        min_frame_time_ms=round(sorted_asc[0], 3),
        p50_frame_time_ms=round(p50_ms, 3),
        p95_frame_time_ms=round(p95_ms, 3),
        p99_frame_time_ms=round(p99_ms, 3),
        max_frame_time_ms=round(sorted_asc[-1], 3),
        avg_fps=round(1000.0 / max(avg_ms, 1e-6), 2),
        low_1_pct_fps=_low_pct_fps(sorted_desc, 0.01),
        low_0_1_pct_fps=_low_pct_fps(sorted_desc, 0.001),
        over_60_budget_count=over_60,
        over_60_budget_pct=round((over_60 / total) * 100.0, 2),
        over_120_budget_count=over_120,
        over_120_budget_pct=round((over_120 / total) * 100.0, 2),
        hitch_count=len(hitches),
        gc_hitch_count=gc_hitches,
        shader_hitch_count=shader_hitches,
        overdraw_spike_count=overdraw_spikes,
        avg_draw_calls=round(sum(f.draw_calls for f in frames) / total, 1),
        max_draw_calls=max(f.draw_calls for f in frames),
        max_overdraw_ratio=round(max(f.overdraw_ratio for f in frames), 3),
        peak_memory_mb=round(max(f.memory_mb for f in frames), 2),
        avg_net_kbps=round(sum(f.net_kbps for f in frames) / total, 2),
        max_net_kbps=round(max(f.net_kbps for f in frames), 2),
        dominant_bottleneck=dominant_bottleneck,
        bottleneck_breakdown=breakdown,
        hitches=hitches[:120],
        parse_warnings=parse_warnings or [],
    )
