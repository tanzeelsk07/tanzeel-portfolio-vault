"""Regression tests executing committed data/ fixtures and presets end-to-end."""

from __future__ import annotations

import json
from pathlib import Path

from token_studio.color_science import audit_cvd_palette, remediate_oklch
from token_studio.exporters import flatten_dtcg_tokens, load_preset_tokens
from token_studio.schemas import UxAuditRequest
from token_studio.validators import audit_ux_components

ROOT = Path(__file__).resolve().parents[1]


def test_presets_resolve_cleanly() -> None:
    presets = load_preset_tokens(ROOT / "presets")
    assert len(presets) == 4
    for doc in presets.values():
        flat = flatten_dtcg_tokens(doc)
        assert len(flat) >= 5


def test_data_fixtures_under_1mb_and_consistent() -> None:
    data_dir = ROOT / "data"
    total_bytes = sum(p.stat().st_size for p in data_dir.glob("*.json"))
    assert 0 < total_bytes < 1024 * 1024

    rem = json.loads((data_dir / "theme_remediation_benchmark.json").read_text(encoding="utf-8"))
    for case in rem[:60]:
        res = remediate_oklch(
            case["fg_hex"],
            case["bg_hex"],
            target_wcag=case["target_wcag"],
            target_apca=case["target_apca"],
            lock_chroma=case["lock_chroma"],
        )
        if case["category"] in ("web_light_remediable", "web_dark_remediable", "game_hud_remediable", "already_compliant"):
            assert res.achieved

    cvd = json.loads((data_dir / "cvd_palette_suite.json").read_text(encoding="utf-8"))
    for pal in cvd[:30]:
        rep = audit_cvd_palette(pal["tokens"], min_delta_e=pal["min_delta_e"])
        assert rep.total_mode_pairs == 24

    ux = json.loads((data_dir / "ux_component_audit_fixtures.json").read_text(encoding="utf-8"))
    for item in ux[:30]:
        req = UxAuditRequest.model_validate(
            {k: v for k, v in item.items() if k not in ("audit_id", "component", "surface")}
        )
        assert isinstance(audit_ux_components(req).passed, bool)


def test_generator_determinism_and_metrics_branches() -> None:
    from token_studio.generator import (
        generate_cvd_palette_cases,
        generate_remediation_cases,
        generate_ux_audit_cases,
    )
    from token_studio.metrics import METRICS

    rem_a = generate_remediation_cases(18, seed=42)
    rem_b = generate_remediation_cases(18, seed=42)
    assert rem_a == rem_b
    assert len({c["category"] for c in rem_a}) == 6

    cvd = generate_cvd_palette_cases(12, seed=42)
    assert len(cvd) == 12
    assert {p["kind"] for p in cvd} == {"collision_trap", "cvd_safe"}

    ux = generate_ux_audit_cases(24, seed=42)
    assert len(ux) == 24

    METRICS.record_http("POST", "/v1/audit", 500, 0.02)
    METRICS.record_remediation(achieved=True)
    METRICS.record_export("css")
    rendered = METRICS.render_prometheus()
    assert 'status="500"' in rendered
    assert 'outcome="achieved"' in rendered
    assert 'format="css"' in rendered

