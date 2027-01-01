#!/usr/bin/env python3
"""Generate deterministic committed fixtures strictly < 1 MiB under data/."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_eval_suite.generator import (  # noqa: E402
    generate_coding_benchmark_cases,
    generate_iaa_cohorts,
    generate_multilingual_fixtures,
    generate_pairwise_votes,
)


def main() -> int:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    files = {
        "pairwise_rlhf_votes.json": generate_pairwise_votes(3300, seed=202706),
        "iaa_cohorts_and_drift.json": generate_iaa_cohorts(seed=202706),
        "coding_grader_suite.json": generate_coding_benchmark_cases(120),
        "multilingual_parity_fixtures.json": generate_multilingual_fixtures(240),
    }

    total_bytes = 0
    for name, payload in files.items():
        raw = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        out = data_dir / name
        out.write_text(raw, encoding="utf-8")
        sz = out.stat().st_size
        total_bytes += sz
        print(f"wrote {out.relative_to(ROOT)} ({sz / 1024:.1f} KiB)")

    print(f"total data/ size: {total_bytes / 1024:.1f} KiB ({total_bytes / (1024 * 1024):.3f} MiB)")
    if total_bytes >= 1024 * 1024:
        raise RuntimeError(f"data/ exceeded 1 MiB cap: {total_bytes} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
