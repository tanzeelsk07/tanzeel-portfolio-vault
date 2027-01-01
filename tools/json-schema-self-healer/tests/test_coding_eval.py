"""Tests for coding-AI tool-call pass@k evaluator and preset schemas."""

from __future__ import annotations

import pytest

from json_healer.coding_eval import (
    evaluate_coding_batch,
    get_preset_schema,
    list_presets,
    unbiased_pass_at_k,
)
from json_healer.exceptions import PresetNotFoundError
from json_healer.schemas import CodingEvalBatchRequest, CodingEvalSampleSchema, HealingPolicy


class TestCodingEval:
    def test_unbiased_pass_at_k_math(self) -> None:
        assert unbiased_pass_at_k(0, 0, 1) == 0.0
        assert unbiased_pass_at_k(4, 0, 0) == 0.0
        assert unbiased_pass_at_k(4, 4, 1) == 1.0
        assert unbiased_pass_at_k(4, 1, 1) == 0.25
        assert unbiased_pass_at_k(2, 1, 5) == 1.0
        assert unbiased_pass_at_k(2, 0, 5) == 0.0
        assert unbiased_pass_at_k(4, 2, 3) == 1.0

    def test_presets_catalog(self) -> None:
        presets = list_presets()
        assert {"defect_report", "sql_query_call", "cpp_patch_envelope", "python_eval_result"}.issubset(presets)
        assert get_preset_schema("defect_report")["required"] == ["tool", "severity", "line", "fix"]
        with pytest.raises(PresetNotFoundError):
            get_preset_schema("nonexistent_preset")

    def test_batch_eval_computes_lift(self) -> None:
        req = CodingEvalBatchRequest(
            k_values=[1, 2],
            samples=[
                CodingEvalSampleSchema(
                    sample_id="S1",
                    preset="defect_report",
                    taxonomy="markdown_fence",
                    policy=HealingPolicy.PERMISSIVE,
                    candidates=[
                        '```json\n{"tool": "lint", "severity": "HIGH", "line": 4, "fix": "Guard ptr"}\n```',
                        "no json here",
                    ],
                ),
                CodingEvalSampleSchema(
                    sample_id="S2",
                    preset="python_eval_result",
                    taxonomy="python_literals",
                    policy=HealingPolicy.PERMISSIVE,
                    candidates=[
                        '{task_id: "TASK_1", verdict: "PASS", tests: {passed: 5, failed: 0}}',
                        '{"task_id": "TASK_2", "verdict": "FAIL", "tests": {"passed": 1, "failed": 1}}',
                    ],
                ),
            ],
        )
        res = evaluate_coding_batch(req)
        assert res.total_samples == 2
        assert res.overall_pass_at_k["pass@1"] > res.raw_pass_at_k["pass@1"]
        assert "markdown_fence" in res.taxonomy_breakdown
        assert res.taxonomy_breakdown["markdown_fence"]["lift"] == 0.5
