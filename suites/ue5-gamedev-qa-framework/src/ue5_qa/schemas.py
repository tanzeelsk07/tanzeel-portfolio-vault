"""Pydantic v2 contracts for telemetry, regression CI, UEFN audits, and rubric grading."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

BottleneckType = Literal["GameThread", "RenderThread", "RHI", "GPU", "Mixed", "Balanced"]
HitchKind = Literal["GC_SPIKE", "SHADER_COMPILE", "OVERDRAW_SPIKE", "FRAME_HITCH"]
GateStatus = Literal["PASS", "WARN", "FAIL"]
RubricLanguage = Literal["cpp", "verse"]
SeverityLevel = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
RubricVerdict = Literal["PASS", "NEEDS_REVISION", "REJECT"]


class FrameSample(BaseModel):
    frame_index: int = Field(ge=0)
    frame_time_ms: float = Field(gt=0.0, le=1000.0)
    game_thread_ms: float = Field(ge=0.0, le=1000.0)
    render_thread_ms: float = Field(ge=0.0, le=1000.0)
    rhi_thread_ms: float = Field(ge=0.0, le=1000.0)
    gpu_time_ms: float = Field(ge=0.0, le=1000.0)
    draw_calls: int = Field(default=0, ge=0)
    niagara_particles: int = Field(default=0, ge=0)
    overdraw_ratio: float = Field(default=1.0, ge=0.0)
    memory_mb: float = Field(default=0.0, ge=0.0)
    gc_pause_ms: float = Field(default=0.0, ge=0.0)
    pso_compiles: int = Field(default=0, ge=0)
    net_kbps: float = Field(default=0.0, ge=0.0)


class HitchEvent(BaseModel):
    frame_index: int
    frame_time_ms: float
    kind: HitchKind
    dominant_thread: BottleneckType
    detail: str


class TelemetryReport(BaseModel):
    build_id: str = "unnamed-build"
    frame_count: int
    avg_frame_time_ms: float
    min_frame_time_ms: float
    p50_frame_time_ms: float
    p95_frame_time_ms: float
    p99_frame_time_ms: float
    max_frame_time_ms: float
    avg_fps: float
    low_1_pct_fps: float
    low_0_1_pct_fps: float
    over_60_budget_count: int
    over_60_budget_pct: float
    over_120_budget_count: int
    over_120_budget_pct: float
    hitch_count: int
    gc_hitch_count: int
    shader_hitch_count: int
    overdraw_spike_count: int
    avg_draw_calls: float
    max_draw_calls: int
    max_overdraw_ratio: float
    peak_memory_mb: float
    avg_net_kbps: float
    max_net_kbps: float
    dominant_bottleneck: BottleneckType
    bottleneck_breakdown: dict[BottleneckType, int]
    hitches: list[HitchEvent]
    parse_warnings: list[str] = Field(default_factory=list)


class TelemetryAnalyzeRequest(BaseModel):
    build_id: str = "local-capture"
    frames: list[FrameSample] = Field(min_length=1)
    budget_60_ms: float = Field(default=16.67, gt=0.0)
    budget_120_ms: float = Field(default=8.33, gt=0.0)
    hitch_multiplier: float = Field(default=1.75, gt=1.0)
    max_draw_calls_budget: int = Field(default=2500, ge=100)
    max_overdraw_budget: float = Field(default=3.5, gt=0.0)


class RegressionThresholds(BaseModel):
    p95_warn_pct: float = Field(default=5.0, ge=0.0)
    p95_fail_pct: float = Field(default=12.0, ge=0.0)
    p99_fail_pct: float = Field(default=15.0, ge=0.0)
    low_1_fps_drop_warn_pct: float = Field(default=5.0, ge=0.0)
    low_1_fps_drop_fail_pct: float = Field(default=12.0, ge=0.0)
    hitch_delta_fail: int = Field(default=3, ge=0)
    memory_warn_pct: float = Field(default=8.0, ge=0.0)
    memory_fail_pct: float = Field(default=18.0, ge=0.0)
    overdraw_fail_delta: float = Field(default=1.0, ge=0.0)


class MetricDelta(BaseModel):
    metric: str
    baseline: float
    candidate: float
    delta: float
    delta_pct: float
    status: GateStatus
    reason: str


class RegressionRequest(BaseModel):
    baseline_build_id: str = "baseline"
    candidate_build_id: str = "candidate"
    baseline_frames: list[FrameSample] = Field(min_length=1)
    candidate_frames: list[FrameSample] = Field(min_length=1)
    thresholds: RegressionThresholds = Field(default_factory=RegressionThresholds)


class RegressionReport(BaseModel):
    baseline_build_id: str
    candidate_build_id: str
    gate: GateStatus
    summary: str
    deltas: list[MetricDelta]
    reasons: list[str]
    baseline_report: TelemetryReport
    candidate_report: TelemetryReport


class AudioZone(BaseModel):
    id: str
    label: str = ""
    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    inner: float = Field(ge=0.0)
    outer: float = Field(gt=0.0)
    reverb: str
    priority: int = Field(default=1, ge=0)
    max_voices: int = Field(default=6, ge=0)


class UefnAuditRequest(BaseModel):
    island_id: str = "citadel-bastion-arena"
    ceiling_units: int = Field(default=100_000, ge=1000)
    warning_ratio: float = Field(default=0.85, gt=0.0, le=1.0)
    tiers: dict[str, int]
    network_kbps_per_client: float = Field(default=18.5, ge=0.0)
    network_budget_kbps: float = Field(default=28.0, gt=0.0)
    max_simultaneous_voices: int = Field(default=24, ge=1)
    audio_zones: list[AudioZone] = Field(default_factory=list)


class UefnAuditFinding(BaseModel):
    category: Literal["MEMORY", "NETWORK", "AUDIO"]
    severity: GateStatus
    message: str


class UefnAuditReport(BaseModel):
    island_id: str
    gate: GateStatus
    used_units: int
    ceiling_units: int
    headroom_units: int
    utilization_pct: float
    tier_shares_pct: dict[str, float]
    top_tier: str
    network_utilization_pct: float
    audio_voice_peak: int
    overlapping_zone_pairs: list[str]
    findings: list[UefnAuditFinding]


class RubricRule(BaseModel):
    rule_id: str
    language: RubricLanguage
    severity: SeverityLevel
    title: str
    penalty: float
    description: str
    remediation: str


class RubricFinding(BaseModel):
    rule_id: str
    severity: SeverityLevel
    line: int
    title: str
    excerpt: str
    remediation: str


class RubricGradeRequest(BaseModel):
    language: RubricLanguage
    code: str
    filename: str = "snippet"


class RubricGradeReport(BaseModel):
    filename: str
    language: RubricLanguage
    score: float
    verdict: RubricVerdict
    findings: list[RubricFinding]
    lines_scanned: int
    blocking_count: int


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str
    version: str
    uptime_seconds: float
