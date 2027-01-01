#!/usr/bin/env python3
"""Generate realistic committed CI/browser sample fixtures under data/ (< 1 MB total)."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from json_healer.coding_eval import PRESET_SCHEMAS  # noqa: E402
from json_healer.generator import (  # noqa: E402
    ALL_TAXONOMIES,
    TAXONOMY_DESCRIPTIONS,
    generate_adversarial_suite,
    generate_case,
)


def main() -> int:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # 1. Adversarial benchmark corpus (~385 KB): 120 cases per taxonomy x 12 = 1,440 cases
    cases = generate_adversarial_suite(per_taxonomy=120, seed=202603, realistic_hard_cases=True)
    adv_payload = {
        "version": "3.0.0",
        "seed": 202603,
        "total_cases": len(cases),
        "taxonomies": TAXONOMY_DESCRIPTIONS,
        "cases": [
            {
                "case_id": c.case_id,
                "taxonomy": c.taxonomy,
                "expected_recoverable": c.expected_recoverable,
                "preset": c.preset,
                "raw": c.raw,
            }
            for c in cases
        ],
    }
    (data_dir / "adversarial_benchmark.json").write_text(
        json.dumps(adv_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 2. Coding-AI tool-call pass@k evaluation dataset (~420 KB total with 384 samples across all 4 presets)
    rng = random.Random(202604)
    samples = []
    for i in range(1, 205):
        tax = ALL_TAXONOMIES[(i - 1) % len(ALL_TAXONOMIES)]
        cands = [generate_case(i * 10 + j, tax, rng, realistic_hard_cases=True).raw for j in range(3)]
        samples.append(
            {
                "sample_id": f"CODE-{i:04d}",
                "preset": "defect_report",
                "taxonomy": tax,
                "policy": "permissive",
                "candidates": cands,
            }
        )
    # Add realistic multi-preset SQL, C++, and Python eval envelopes (60 each = +180 samples)
    for i in range(1, 61):
        lim = rng.randint(5, 250)
        dialect = rng.choice(("postgresql", "sqlite", "duckdb"))
        samples.append(
            {
                "sample_id": f"SQL-{i:04d}",
                "preset": "sql_query_call",
                "taxonomy": "markdown_fence" if i % 2 else "single_and_smart_quotes",
                "policy": "permissive",
                "candidates": [
                    f'```json\n{{"function": "execute_readonly_sql", "arguments": {{"dialect": "{dialect.upper()}", "sql": "SELECT id, amount FROM ledger LIMIT {lim}", "limit": "{lim}"}}}}\n```',
                    f'{{"function": "execute_readonly_sql", "arguments": {{"dialect": "{dialect}", "sql": "SELECT count(*) FROM events", "limit": {lim}}}}}',
                    "Sorry, I cannot run SQL without schema access.",
                ],
            }
        )
        line_no = rng.randint(10, 420)
        bug = rng.choice(("GC_DANGLING_PTR", "ANIM_THREAD_RACE", "SYNC_LOAD_HITCH", "RPC_FLOOD", "NULL_DEREF"))
        sev = rng.choice(("CRITICAL", "HIGH", "MEDIUM", "LOW"))
        samples.append(
            {
                "sample_id": f"CPP-{i:04d}",
                "preset": "cpp_patch_envelope",
                "taxonomy": "comments_and_trailing_commas",
                "policy": "permissive",
                "candidates": [
                    f'{{\n // audit fix {line_no}\n "file_path": "Source/Combat/Module_{i}.cpp",\n "bug_class": "{bug}",\n "severity": "{sev}",\n "patch_diff": "- OldCall();\\n+ GuardedCall();",\n "tags": ["ue5", "ue5", "perf"],\n}}',
                    f'{{"file_path": "a.cpp", "bug_class": "UNKNOWN_BUG", "severity": "{sev}", "patch_diff": "x"}}',
                    f'{{"file_path": "Source/Anim/State_{i}.cpp", "bug_class": "{bug}", "severity": "{sev}", "patch_diff": "Move read to game thread"}}',
                ],
            }
        )
        passed = rng.randint(5, 25)
        failed = rng.randint(0, 4)
        samples.append(
            {
                "sample_id": f"PY-{i:04d}",
                "preset": "python_eval_result",
                "taxonomy": "python_literals",
                "policy": "permissive",
                "candidates": [
                    f'{{"task_id": "TASK_{i:03d}", "verdict": "PASS", "confidence": 0.92, "tests": {{"passed": {passed}, "failed": {failed}}}}}',
                    f'{{task_id: \'TASK_{i:03d}\', verdict: \'NEEDS_REVEW\', confidence: "0.75", tests: {{passed: {passed}, failed: {failed},}}}}',
                    "Evaluation aborted mid-run.",
                ],
            }
        )
    (data_dir / "coding_eval_samples.json").write_text(
        json.dumps({"version": "3.0.0", "samples": samples}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # 3. Preset tool-call schemas & sample JSONL batch
    (data_dir / "tool_call_schemas.json").write_text(
        json.dumps(PRESET_SCHEMAS, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    (data_dir / "batch_smoke.jsonl").write_text(
        "\n".join(json.dumps(c.raw, ensure_ascii=False) for c in cases[:180]) + "\n",
        encoding="utf-8",
    )

    models = ("llama-3-70b", "gpt-4o-mini", "qwen-2.5-coder", "deepseek-v3")
    captures = [
        {
            "capture_id": f"CAP-{idx:04d}",
            "model_family": models[idx % len(models)],
            "taxonomy": c.taxonomy,
            "preset": c.preset,
            "expected_recoverable": c.expected_recoverable,
            "temperature": (0.0, 0.2, 0.5, 0.8)[idx % 4],
            "raw": c.raw,
        }
        for idx, c in enumerate(cases[:220], start=1)
    ]
    (data_dir / "multi_model_capture_batch.json").write_text(
        json.dumps({"version": "3.0.0", "total": len(captures), "captures": captures}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    total_kb = sum(p.stat().st_size for p in data_dir.iterdir() if p.is_file()) / 1024.0
    print(f"Generated committed sample fixtures in data/: {total_kb:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
