#!/usr/bin/env python3
"""Runnable CI/eval gate example demonstrating strict vs permissive healing."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from json_healer.coding_eval import get_preset_schema  # noqa: E402
from json_healer.pipeline import heal_document  # noqa: E402
from json_healer.schemas import HealingPolicy  # noqa: E402


def main() -> int:
    schema = get_preset_schema("defect_report")
    samples = [
        '```json\n{tool: "verify_gc_ref", severity: "HIGH", line: 0x1c, fix: "Use TWeakObjectPtr",}\n```',
        '{"tol": "scan_sql_nulls", "severity": "CRITCAL", "line": "44", "fix": "Bind SQL param", "extra": 1}',
        "Sorry, I cannot emit structured JSON without the source file.",
    ]
    for idx, raw in enumerate(samples, start=1):
        strict = heal_document(raw, schema, policy=HealingPolicy.STRICT, include_diff=False)
        perm = heal_document(raw, schema, policy=HealingPolicy.PERMISSIVE, include_diff=False)
        print(
            json.dumps(
                {
                    "sample": idx,
                    "strict_status": strict.status,
                    "strict_ok": strict.ok,
                    "permissive_status": perm.status,
                    "permissive_ok": perm.ok,
                    "patch_ops": len(perm.patch),
                },
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
