#!/usr/bin/env python3
"""Reproducible adversarial benchmark reporting per-taxonomy repair rates, abstention accuracy, and latency."""

from __future__ import annotations

import json
import statistics
import sys
import time
import tracemalloc
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from json_healer.coding_eval import evaluate_coding_batch, get_preset_schema  # noqa: E402
from json_healer.generator import (  # noqa: E402
    ALL_TAXONOMIES,
    RECOVERABLE_TAXONOMIES,
    UNRECOVERABLE_TAXONOMIES,
    generate_adversarial_suite,
)
from json_healer.pipeline import heal_document  # noqa: E402
from json_healer.schemas import CodingEvalBatchRequest, CodingEvalSampleSchema, HealingPolicy  # noqa: E402


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def main() -> int:
    data_path = ROOT / "data" / "adversarial_benchmark.json"
    if data_path.is_file():
        doc = json.loads(data_path.read_text(encoding="utf-8"))
        cases = doc["cases"]
    else:
        raw_cases = generate_adversarial_suite(per_taxonomy=80, seed=202603, realistic_hard_cases=True)
        cases = [
            {
                "case_id": c.case_id,
                "taxonomy": c.taxonomy,
                "expected_recoverable": c.expected_recoverable,
                "preset": c.preset,
                "raw": c.raw,
            }
            for c in raw_cases
        ]

    schema = get_preset_schema("defect_report")
    tracemalloc.start()

    policy_reports: dict[str, dict[str, object]] = {}
    for policy in (HealingPolicy.STRICT, HealingPolicy.PERMISSIVE):
        latencies_ms: list[float] = []
        tax_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "ok": 0, "rejected": 0, "raw_ok": 0})
        tp = fp = fn = tn = 0

        t_start = time.perf_counter()
        for c in cases:
            raw = str(c["raw"])
            tax = str(c["taxonomy"])
            expected_rec = bool(c["expected_recoverable"])

            raw_valid = False
            try:
                loaded = json.loads(raw)
                if (
                    isinstance(loaded, dict)
                    and loaded.get("severity") in {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
                    and isinstance(loaded.get("line"), int)
                    and loaded["line"] >= 1
                    and loaded.get("tool")
                    and loaded.get("fix")
                ):
                    raw_valid = True
            except (json.JSONDecodeError, TypeError):
                pass

            t0 = time.perf_counter()
            res = heal_document(raw, schema, policy=policy, include_diff=False, include_patch=True, record_metrics=False)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

            st = tax_stats[tax]
            st["total"] += 1
            if raw_valid:
                st["raw_ok"] += 1
            if res.ok:
                st["ok"] += 1
            else:
                st["rejected"] += 1

            if expected_rec and res.ok:
                tp += 1
            elif not expected_rec and res.ok:
                fp += 1
            elif expected_rec and not res.ok:
                fn += 1
            else:
                tn += 1

        wall_s = max(1e-6, time.perf_counter() - t_start)
        latencies_ms.sort()
        rec_total = tp + fn
        unrec_total = tn + fp
        precision = tp / max(1, tp + fp)
        recall = tp / max(1, rec_total)
        f1 = 2 * precision * recall / max(1e-9, precision + recall)
        abstention_acc = tn / max(1, unrec_total)

        per_tax = {}
        for tax in ALL_TAXONOMIES:
            st = tax_stats[tax]
            tot = max(1, st["total"])
            per_tax[tax] = {
                "recoverable": tax in RECOVERABLE_TAXONOMIES,
                "total": st["total"],
                "raw_valid_rate": round(st["raw_ok"] / tot, 4),
                "healed_ok_rate": round(st["ok"] / tot, 4),
                "rejected_rate": round(st["rejected"] / tot, 4),
            }

        policy_reports[policy.value] = {
            "total_cases": len(cases),
            "throughput_rps": round(len(cases) / wall_s, 1),
            "latency_p50_ms": round(_percentile(latencies_ms, 50), 4),
            "latency_p95_ms": round(_percentile(latencies_ms, 95), 4),
            "latency_p99_ms": round(_percentile(latencies_ms, 99), 4),
            "latency_mean_ms": round(statistics.fmean(latencies_ms), 4),
            "recoverable_repair_rate": round(recall, 4),
            "unrecoverable_rejection_accuracy": round(abstention_acc, 4),
            "false_positive_heals": fp,
            "confusion_matrix": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "per_taxonomy": per_tax,
        }

    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    coding_eval_summary: dict[str, object] = {}
    eval_path = ROOT / "data" / "coding_eval_samples.json"
    if eval_path.is_file():
        edoc = json.loads(eval_path.read_text(encoding="utf-8"))
        samples = [CodingEvalSampleSchema.model_validate(s) for s in edoc["samples"]]
        report = evaluate_coding_batch(CodingEvalBatchRequest(samples=samples, k_values=[1, 3]))
        coding_eval_summary = {
            "total_samples": report.total_samples,
            "raw_pass_at_k": report.raw_pass_at_k,
            "healed_pass_at_k": report.overall_pass_at_k,
        }

    out = {
        "benchmark_version": "3.0.0",
        "peak_memory_mb": round(peak_bytes / (1024 * 1024), 2),
        "recoverable_taxonomies": len(RECOVERABLE_TAXONOMIES),
        "unrecoverable_taxonomies": len(UNRECOVERABLE_TAXONOMIES),
        "policies": policy_reports,
        "coding_eval": coding_eval_summary,
    }
    artifacts_dir = ROOT / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    (artifacts_dir / "benchmark_report.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
