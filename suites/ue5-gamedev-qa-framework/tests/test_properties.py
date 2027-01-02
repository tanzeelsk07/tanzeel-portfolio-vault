"""Hypothesis property-based tests for telemetry, regression, and rubric grader invariants."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from ue5_qa.regression.comparator import compare_builds
from ue5_qa.rubric_grader.grader import grade_submission
from ue5_qa.schemas import FrameSample
from ue5_qa.telemetry.analyzer import analyze_frames

frame_ms_strategy = st.lists(
    st.floats(min_value=1.0, max_value=120.0, allow_nan=False, allow_infinity=False),
    min_size=1,
    max_size=80,
)


def _to_samples(values: list[float]) -> list[FrameSample]:
    return [
        FrameSample(
            frame_index=i,
            frame_time_ms=v,
            game_thread_ms=v * 0.45,
            render_thread_ms=v * 0.35,
            rhi_thread_ms=v * 0.15,
            gpu_time_ms=v * 0.85,
            memory_mb=3000.0 + i,
        )
        for i, v in enumerate(values)
    ]


@given(frame_ms_strategy)
@settings(max_examples=40, deadline=None)
def test_percentiles_monotonic_and_fps_inversion_bounds(values: list[float]) -> None:
    report = analyze_frames(_to_samples(values))
    assert report.min_frame_time_ms <= report.p50_frame_time_ms <= report.p95_frame_time_ms <= report.p99_frame_time_ms <= report.max_frame_time_ms
    assert report.avg_fps > 0.0
    assert report.low_0_1_pct_fps <= report.low_1_pct_fps + 0.02
    expected_avg_fps = 1000.0 / (sum(values) / len(values))
    assert abs(report.avg_fps - expected_avg_fps) < 0.25


@given(frame_ms_strategy)
@settings(max_examples=30, deadline=None)
def test_regression_self_comparison_always_passes(values: list[float]) -> None:
    report = analyze_frames(_to_samples(values), build_id="self")
    assert compare_builds(report, report).gate == "PASS"


@given(st.text(max_size=400), st.sampled_from(["cpp", "verse"]))
@settings(max_examples=60, deadline=None)
def test_rubric_grader_never_crashes_on_arbitrary_text(text: str, lang: str) -> None:
    rep = grade_submission(text, lang)  # type: ignore[arg-type]
    assert 0.0 <= rep.score <= 100.0
    assert rep.verdict in {"PASS", "NEEDS_REVISION", "REJECT"}
