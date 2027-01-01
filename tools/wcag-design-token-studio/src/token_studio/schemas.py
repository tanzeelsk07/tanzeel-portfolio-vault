"""Strict Pydantic v2 schemas for contrast audits, OKLCH remediation, CVD checks, UX audits, and exports."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CvdMode(StrEnum):
    NORMAL = "normal"
    PROTANOPIA = "protanopia"
    DEUTERANOPIA = "deuteranopia"
    TRITANOPIA = "tritanopia"
    ACHROMATOPSIA = "achromatopsia"


class ExportFormat(StrEnum):
    CSS = "css"
    SCSS = "scss"
    TAILWIND = "tailwind"
    TAILWIND_JSON = "tailwind_json"
    W3C = "w3c"
    FIGMA = "figma"
    UNREAL_JSON = "unreal_json"
    UNREAL_INI = "unreal_ini"
    ANDROID_XML = "android_xml"


class ContrastPairResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fg: str
    fg_hex: str
    bg: str
    bg_hex: str
    wcag_ratio: float
    wcag_grade: str
    passes_aa: bool
    passes_aaa: bool
    passes_ui_non_text: bool
    apca_lc: float
    apca_grade: str


class PaletteAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tokens: dict[str, str] = Field(min_length=2)
    min_ratio: float = Field(default=4.5, ge=1.0, le=21.0)


class PaletteAuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_pairs: int
    passing_pairs: int
    aaa_pairs: int
    apca_readable_pairs: int
    min_ratio: float
    pairs: list[ContrastPairResult]


class RemediationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fg_hex: str
    bg_hex: str
    target_wcag: float = Field(default=4.5, ge=1.0, le=21.0)
    target_apca: float | None = Field(default=None, ge=0.0, le=106.0)
    lock_chroma: bool = False


class RemediationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fg_before: str
    fg_after: str
    bg_hex: str
    target_wcag: float
    target_apca: float | None = None
    wcag_before: float
    wcag_after: float
    apca_before: float
    apca_after: float
    delta_l: float
    delta_c: float
    delta_h: float
    achieved: bool
    strategy: str


class CvdAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tokens: dict[str, str] = Field(min_length=2)
    min_delta_e: float = Field(default=0.08, ge=0.01, le=1.0)


class CvdCollisionPair(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: CvdMode
    token_a: str
    token_b: str
    sim_a: str
    sim_b: str
    delta_e: float


class CvdAuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    simulated: dict[str, dict[str, str]]
    total_mode_pairs: int
    distinguishable_pairs: int
    separation_rate: float
    collisions: list[CvdCollisionPair]


class ExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tokens: dict[str, Any]
    format: ExportFormat = ExportFormat.CSS
    dark_tokens: dict[str, Any] | None = None


class ExportResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: ExportFormat
    token_count: int
    output: str


class FocusItemSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: str
    tab_index: int = 0
    has_aria_label: bool = True
    traps_focus: bool = False


class TouchTargetSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    control_id: str
    width_px: float = Field(ge=0.0)
    height_px: float = Field(ge=0.0)
    platform: str = "web"  # "web" (44px) | "mobile" (48px)


class TypographySpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_px: float = Field(default=16.0, ge=8.0, le=40.0)
    scale_ratio: float = Field(default=1.25, ge=1.0, le=2.5)
    body_line_height: float = Field(default=1.5, ge=0.8, le=3.0)
    clamp_expression: str = ""


class MotionSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    effect_id: str
    duration_ms: int = Field(ge=0)
    flashes_per_sec: float = Field(default=0.0, ge=0.0)
    respects_reduced_motion: bool = True


class UxAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    focus_ring_fg: str = "#5aa7ff"
    focus_ring_bg: str = "#0a0f16"
    focus_outline_px: float = 2.0
    focus_items: list[FocusItemSpec] = Field(default_factory=list)
    touch_targets: list[TouchTargetSpec] = Field(default_factory=list)
    typography: TypographySpec | None = None
    motions: list[MotionSpec] = Field(default_factory=list)


class UxFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    check: str
    severity: str  # "FAIL" | "WARN" | "PASS"
    target: str
    message: str


class UxAuditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    failures: int
    warnings: int
    focus_ring_ratio: float
    findings: list[UxFinding]


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
    version: str
    checks: dict[str, Any]
