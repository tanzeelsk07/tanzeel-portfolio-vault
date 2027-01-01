#!/usr/bin/env python3
"""Build deterministic sample fixtures strictly < 1 MiB under data/."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ecom_ops.generator import (  # noqa: E402
    generate_compliance_cases,
    generate_journeys,
    generate_orders,
    generate_tickets,
)
from ecom_ops.marketing import calculate_sample_size_mde  # noqa: E402


def _ab_history() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for i in range(60):
        base = round(0.02 + (i % 10) * 0.008, 4)
        mde = round(0.10 + (i % 5) * 0.05, 2)
        rows.append(
            {
                "experiment_id": f"EXP-{i + 1:04d}",
                "surface": ("checkout_upi", "pdp_cta", "cart_upsell", "banner_copy")[i % 4],
                "baseline_rate": base,
                "mde_relative": mde,
                "required_per_arm": calculate_sample_size_mde(base, mde),
                "control_visitors": 5000 + (i % 6) * 500,
                "treatment_visitors": 5000 + (i % 6) * 500 + (300 if i % 7 == 0 else 0),
                "srm_injected": (i % 7 == 0),
            }
        )
    return rows


def main() -> int:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "orders_sample.json": generate_orders(1500, seed=202707),
        "support_tickets_sample.json": generate_tickets(450, seed=202707),
        "marketing_journeys_sample.json": generate_journeys(750, seed=202707),
        "compliance_cases.json": generate_compliance_cases(),
        "ab_experiments_sample.json": _ab_history(),
    }
    total = 0
    for name, payload in files.items():
        raw = json.dumps(payload, indent=2) + "\n"
        out = data_dir / name
        out.write_text(raw, encoding="utf-8")
        sz = out.stat().st_size
        total += sz
        print(f"wrote {out.relative_to(ROOT)} ({sz / 1024:.1f} KiB)")
    print(f"total data/ size: {total / 1024:.1f} KiB ({total / (1024 * 1024):.3f} MiB)")
    if total >= 1024 * 1024:
        raise RuntimeError(f"data/ exceeded 1 MiB cap: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
