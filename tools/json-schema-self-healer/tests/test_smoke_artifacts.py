"""Integration check for committed data/ fixtures (< 1 MB) and smoke scale profile planning."""

from __future__ import annotations

import json
from pathlib import Path

from json_healer.coding_eval import evaluate_coding_batch, get_preset_schema
from json_healer.pipeline import heal_document
from json_healer.schemas import CodingEvalBatchRequest, CodingEvalSampleSchema, HealingPolicy

ROOT = Path(__file__).resolve().parents[1]


def test_committed_data_under_1mb_and_valid() -> None:
    data_dir = ROOT / "data"
    assert data_dir.is_dir()
    files = [p for p in data_dir.iterdir() if p.is_file() and not p.name.startswith(".")]
    assert files
    total_bytes = sum(p.stat().st_size for p in files)
    assert total_bytes < 1024 * 1024, f"data/ exceeded 1 MB: {total_bytes}"

    adv = json.loads((data_dir / "adversarial_benchmark.json").read_text(encoding="utf-8"))
    assert adv["total_cases"] >= 900
    schema = get_preset_schema("defect_report")
    # Spot-check 24 cases (2 per taxonomy approx)
    for case in adv["cases"][:24]:
        res = heal_document(case["raw"], schema, policy=HealingPolicy.PERMISSIVE, include_diff=False, include_patch=False)
        assert res.status in {"valid", "repaired", "unrecoverable", "schema_invalid"}

    eval_doc = json.loads((data_dir / "coding_eval_samples.json").read_text(encoding="utf-8"))
    samples = [CodingEvalSampleSchema.model_validate(s) for s in eval_doc["samples"][:20]]
    report = evaluate_coding_batch(CodingEvalBatchRequest(samples=samples, k_values=[1, 3]))
    assert report.overall_pass_at_k["pass@1"] >= report.raw_pass_at_k["pass@1"]

    from json_healer.patch import apply_rfc6902_patch, generate_rfc6902_patch

    rfc_doc = json.loads((data_dir / "rfc6902_conformance_cases.json").read_text(encoding="utf-8"))
    for vec in rfc_doc["cases"]:
        ops = generate_rfc6902_patch(vec["source"], vec["target"])
        assert apply_rfc6902_patch(vec["source"], ops) == vec["target"], vec["id"]

    cap_doc = json.loads((data_dir / "multi_model_capture_batch.json").read_text(encoding="utf-8"))
    assert cap_doc["total"] >= 200
    for cap in cap_doc["captures"][:20]:
        out = heal_document(cap["raw"], schema, policy=HealingPolicy.PERMISSIVE, include_diff=False, include_patch=False)
        assert out.status in {"valid", "repaired", "unrecoverable", "schema_invalid"}
