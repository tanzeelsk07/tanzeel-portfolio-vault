"""Unit tests for W3C DTCG parser, alias cycle checks, preset loader, and all 9 exporters."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from token_studio.exceptions import DtcgParseError, ExportFormatError, PresetNotFoundError
from token_studio.exporters import export_tokens, flatten_dtcg_tokens, load_preset_tokens, parse_dtcg


def test_dtcg_nested_alias_resolution() -> None:
    doc = {
        "$description": "sample",
        "primitive": {"ink": {"$value": "#101620", "$type": "color"}},
        "semantic": {"text": {"$value": "{primitive.ink}", "$type": "color"}},
        "flat_leaf": "#ffffff",
    }
    parsed = parse_dtcg(doc)
    assert parsed["semantic.text"] == "#101620"
    assert parsed["flat_leaf"] == "#ffffff"
    assert flatten_dtcg_tokens(doc)["semantic-text"] == "#101620"


def test_dtcg_error_cases() -> None:
    with pytest.raises(DtcgParseError):
        parse_dtcg({"a": {"$value": 123}})  # type: ignore[dict-item]
    with pytest.raises(DtcgParseError):
        parse_dtcg({"a": 42})
    with pytest.raises(DtcgParseError):
        parse_dtcg({"a": {"$value": "{missing}"}})
    with pytest.raises(DtcgParseError):
        parse_dtcg({"a": {"$value": "{b}"}, "b": {"$value": "{a}"}})
    with pytest.raises(DtcgParseError):
        parse_dtcg(["bad"])  # type: ignore[arg-type]


def test_preset_loader(tmp_path: Path) -> None:
    presets_dir = Path(__file__).resolve().parents[1] / "presets"
    loaded = load_preset_tokens(presets_dir)
    assert "obsidian_game_hud" in loaded
    single = load_preset_tokens(presets_dir, preset_id="obsidian_game_hud")
    assert list(single.keys()) == ["obsidian_game_hud"]
    with pytest.raises(PresetNotFoundError):
        load_preset_tokens(presets_dir, preset_id="nonexistent")
    assert load_preset_tokens(tmp_path / "missing") == {}


def test_all_exporters_and_dark_theme() -> None:
    light = {"bg-canvas": "#f6f3ee", "fg-primary": "#151921"}
    dark = {"bg-canvas": "#06090e", "fg-primary": "#f6f1e7"}

    assert export_tokens({}, "css") == ":root {\n\n}\n"
    css_dual = export_tokens(light, "css", dark_tokens=dark)
    assert "light-dark(#f6f3ee, #06090e)" in css_dual
    assert "$color-bg-canvas" in export_tokens(light, "scss")
    assert "@theme" in export_tokens(light, "tailwind")
    tw_json = json.loads(export_tokens(light, "tailwind_json"))
    assert tw_json["theme"]["extend"]["colors"]["fg-primary"] == "#151921"
    assert "<resources>" in export_tokens(light, "android_xml")
    w3c = json.loads(export_tokens(light, "w3c"))
    assert w3c["bg-canvas"]["$value"] == "#f6f3ee"
    figma = json.loads(export_tokens(light, "figma", dark_tokens=dark))
    assert figma["modes"] == ["default", "dark"]
    ue_json = json.loads(export_tokens(dark, "unreal_json"))
    assert "SlateColorPalette" in ue_json
    assert "LinearColor" in ue_json["SlateColorPalette"]["bg_canvas"]
    ue_ini = export_tokens(dark, "unreal_ini")
    assert "[/Script/SlateCore.DesignTokenTheme]" in ue_ini
    with pytest.raises(ExportFormatError):
        export_tokens(light, "bogus_format")
