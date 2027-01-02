"""Tests for Unreal Insights telemetry parsing, UEFN auditing, and build regression CI."""

from __future__ import annotations

import pytest

from ue5_qa.exceptions import TraceParseError, UefnManifestError
from ue5_qa.generator import generate_frames
from ue5_qa.regression.comparator import compare_builds
from ue5_qa.schemas import AudioZone, FrameSample, UefnAuditRequest
from ue5_qa.telemetry.analyzer import analyze_frames, classify_bottleneck, parse_trace_csv, parse_trace_json
from ue5_qa.telemetry.uefn_audit import audit_uefn_island


def test_parse_csv_aliases_and_malformed_rows() -> None:
    raw = (
        "frame,frametime,gt_ms,rt_ms,rhi_ms,gpu_ms,draw_calls,overdraw,memory_mb,gc_ms,pso_compiles,net_kbps\n"
        "0,10.5,4.2,3.8,1.9,9.5,1200,1.4,3200,0,0,15.2\n"
        "bad,not_a_number,0,0,0,0,0,0,0,0,0,0\n"
        "1,22.4,19.1,5.2,2.1,8.0,1500,1.8,3250,14.2,0,16.1\n"
        "2,,0,0,0,0,0,0,0,0,0,0\n"
    )
    frames, warnings = parse_trace_csv(raw)
    assert len(frames) == 2
    assert len(warnings) == 2
    assert frames[0].frame_time_ms == pytest.approx(10.5)
    assert frames[1].gc_pause_ms == pytest.approx(14.2)


def test_parse_csv_and_json_error_paths() -> None:
    with pytest.raises(TraceParseError):
        parse_trace_csv("   ")
    with pytest.raises(TraceParseError):
        parse_trace_csv("frame,gpu_ms\n0,5.0\n")
    with pytest.raises(TraceParseError):
        parse_trace_csv("frame_time_ms\nbad\n")
    with pytest.raises(TraceParseError):
        parse_trace_json("{not-json")
    with pytest.raises(TraceParseError):
        parse_trace_json('{"frames": []}')
    with pytest.raises(TraceParseError):
        parse_trace_json('["not-an-object", {"frame_time_ms": -1}]')
    with pytest.raises(TraceParseError):
        analyze_frames([])


def test_parse_json_skips_bad_entries_and_defaults_index() -> None:
    payload = '[{"frame_time_ms": 11.2, "game_thread_ms": 5.0, "render_thread_ms": 4.0, "rhi_thread_ms": 2.0, "gpu_time_ms": 10.5}, "junk"]'
    frames, warnings = parse_trace_json(payload)
    assert len(frames) == 1
    assert frames[0].frame_index == 0
    assert len(warnings) == 1


def test_classify_all_bottlenecks() -> None:
    zero = FrameSample(frame_index=0, frame_time_ms=1.0, game_thread_ms=0, render_thread_ms=0, rhi_thread_ms=0, gpu_time_ms=0)
    assert classify_bottleneck(zero) == "Balanced"
    bal = FrameSample(frame_index=1, frame_time_ms=7.5, game_thread_ms=6.9, render_thread_ms=6.6, rhi_thread_ms=2.0, gpu_time_ms=6.8)
    assert classify_bottleneck(bal) == "Balanced"
    mix = FrameSample(frame_index=2, frame_time_ms=15.0, game_thread_ms=14.0, render_thread_ms=13.5, rhi_thread_ms=3.0, gpu_time_ms=10.0)
    assert classify_bottleneck(mix) == "Mixed"
    assert classify_bottleneck(generate_frames(1, scenario="gamethread_bound", seed=1)[0]) == "GameThread"
    assert classify_bottleneck(generate_frames(1, scenario="renderthread_bound", seed=1)[0]) == "RenderThread"
    assert classify_bottleneck(generate_frames(1, scenario="rhi_bound", seed=1)[0]) == "RHI"
    assert classify_bottleneck(generate_frames(1, scenario="gpu_bound", seed=1)[0]) == "GPU"


def test_analyze_hitches_and_generator_scenarios() -> None:
    baseline = [
        FrameSample(frame_index=i, frame_time_ms=10.0, game_thread_ms=5.0, render_thread_ms=4.0, rhi_thread_ms=2.0, gpu_time_ms=9.0)
        for i in range(6)
    ]
    custom = [
        *baseline,
        FrameSample(frame_index=6, frame_time_ms=30.0, game_thread_ms=25.0, render_thread_ms=5.0, rhi_thread_ms=2.0, gpu_time_ms=9.0, gc_pause_ms=12.0),
        FrameSample(frame_index=7, frame_time_ms=28.0, game_thread_ms=6.0, render_thread_ms=24.0, rhi_thread_ms=2.0, gpu_time_ms=12.0, pso_compiles=3),
        FrameSample(frame_index=8, frame_time_ms=29.0, game_thread_ms=6.0, render_thread_ms=6.0, rhi_thread_ms=2.0, gpu_time_ms=26.0, overdraw_ratio=4.6, draw_calls=2900),
        FrameSample(frame_index=9, frame_time_ms=27.0, game_thread_ms=25.0, render_thread_ms=6.0, rhi_thread_ms=2.0, gpu_time_ms=9.0),
    ]
    rep = analyze_frames(custom, build_id="soak")
    kinds = {h.kind for h in rep.hitches}
    assert kinds == {"GC_SPIKE", "SHADER_COMPILE", "OVERDRAW_SPIKE", "FRAME_HITCH"}
    assert rep.low_0_1_pct_fps <= rep.low_1_pct_fps <= rep.avg_fps + 0.01

    hitchy = generate_frames(120, scenario="hitchy_combat", seed=9)
    assert analyze_frames(hitchy).hitch_count >= 3
    mixed = generate_frames(10, scenario="mixed_bound", seed=3)
    assert len(mixed) == 10


def test_regression_comparator_pass_warn_fail() -> None:
    base = analyze_frames(generate_frames(200, scenario="balanced", seed=10), build_id="base")
    assert compare_builds(base, base).gate == "PASS"

    bad = analyze_frames(generate_frames(200, scenario="regressed_candidate", seed=20), build_id="bad")
    rep_fail = compare_builds(base, bad)
    assert rep_fail.gate == "FAIL"
    assert len(rep_fail.reasons) >= 1

    # Construct a soft WARN case (mild p95 drift + 1 extra hitch + 0.0 baseline corner case).
    zero_base = base.model_copy(update={"hitch_count": 0, "p95_frame_time_ms": 10.0, "p99_frame_time_ms": 12.0, "low_1_pct_fps": 60.0, "peak_memory_mb": 1000.0, "max_overdraw_ratio": 1.5})
    soft_cand = zero_base.model_copy(update={"build_id": "soft", "hitch_count": 1, "p95_frame_time_ms": 10.8, "low_1_pct_fps": 55.5, "peak_memory_mb": 1100.0})
    rep_warn = compare_builds(zero_base, soft_cand)
    assert rep_warn.gate == "WARN"
    assert len(rep_warn.reasons) >= 3


def test_uefn_audit_pass_warn_fail_and_errors() -> None:
    with pytest.raises(UefnManifestError):
        audit_uefn_island(UefnAuditRequest(tiers={}))
    with pytest.raises(UefnManifestError):
        audit_uefn_island(UefnAuditRequest(tiers={"meshes": -1}))

    pass_rep = audit_uefn_island(
        UefnAuditRequest(
            tiers={"meshes": 20000, "textures": 15000},
            network_kbps_per_client=18.0,
            audio_zones=[
                AudioZone(id="a", x=0.1, y=0.1, inner=20, outer=50, reverb="OpenSky", max_voices=4),
                AudioZone(id="b", x=0.9, y=0.9, inner=20, outer=50, reverb="Cavern", max_voices=4),
            ],
        )
    )
    assert pass_rep.gate == "PASS"

    warn_rep = audit_uefn_island(
        UefnAuditRequest(
            tiers={"meshes": 88000},
            network_kbps_per_client=25.0,
            network_budget_kbps=28.0,
            max_simultaneous_voices=10,
            audio_zones=[
                AudioZone(id="a", x=0.4, y=0.4, inner=20, outer=180, reverb="Stone", max_voices=8),
                AudioZone(id="b", x=0.5, y=0.4, inner=20, outer=180, reverb="Hall", max_voices=8),
            ],
        )
    )
    assert warn_rep.gate == "WARN"
    assert "a+b" in warn_rep.overlapping_zone_pairs

    fail_rep = audit_uefn_island(
        UefnAuditRequest(
            tiers={"meshes": 105000},
            network_kbps_per_client=34.0,
            audio_zones=[AudioZone(id="bad", x=0.2, y=0.2, inner=80, outer=40, reverb="Room", max_voices=4)],
        )
    )
    assert fail_rep.gate == "FAIL"
    assert len(fail_rep.findings) >= 3
