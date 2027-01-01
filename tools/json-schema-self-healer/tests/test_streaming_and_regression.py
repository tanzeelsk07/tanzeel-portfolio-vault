"""Tests for StreamingJsonHealer and the curated real-world regression corpus."""

from __future__ import annotations

import json
from pathlib import Path

from json_healer.coding_eval import get_preset_schema
from json_healer.pipeline import heal_document
from json_healer.schemas import HealingPolicy
from json_healer.streaming import StreamingJsonHealer

ROOT = Path(__file__).resolve().parents[1]


def test_streaming_json_healer_incremental_and_finalize() -> None:
    schema = get_preset_schema("defect_report")
    streamer = StreamingJsonHealer(schema=schema, policy=HealingPolicy.PERMISSIVE)

    s1 = streamer.feed('```json\n{"tool": "lint_stream", ')
    assert s1.chunk_count == 1
    assert s1.total_chars > 10
    assert s1.response.status in {"unrecoverable", "schema_invalid", "repaired"}

    s2 = streamer.feed('"severity": "CRITCAL", "line": "14", ')
    assert s2.chunk_count == 2

    s3 = streamer.feed('"fix": "Flush chunk buffer"}\n```')
    assert s3.response.ok
    assert s3.response.parsed["severity"] == "CRITICAL"
    assert s3.response.parsed["line"] == 14

    final = streamer.finalize(include_diff=True, include_patch=True)
    assert final.ok
    assert "@@" in final.diff
    assert isinstance(final.patch, list)

    streamer.reset()
    assert streamer.buffer == ""


def test_curated_real_world_regression_cases() -> None:
    corpus = json.loads((ROOT / "data" / "real_world_regression_cases.json").read_text(encoding="utf-8"))
    for item in corpus["cases"]:
        schema = get_preset_schema(item["preset"])
        policy = HealingPolicy(item["policy"])
        res = heal_document(item["raw"], schema, policy=policy, include_diff=False, include_patch=True)
        assert res.ok is item["expect_ok"], f"{item['id']} ({item['label']}): {res}"
