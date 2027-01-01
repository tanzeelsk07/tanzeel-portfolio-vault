#!/usr/bin/env python3
"""Run reproducible WCAG/APCA OKLCH remediation, CVD separation, and latency benchmarks."""

from __future__ import annotations

import json
import resource
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from token_studio.color_science import audit_cvd_palette, remediate_oklch  # noqa: E402
from token_studio.schemas import UxAuditRequest  # noqa: E402
from token_studio.validators import audit_ux_components  # noqa: E402


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def main() -> int:
    rem_path = ROOT / "data" / "theme_remediation_benchmark.json"
    cvd_path = ROOT / "data" / "cvd_palette_suite.json"
    ux_path = ROOT / "data" / "ux_component_audit_fixtures.json"

    rem_cases: list[dict[str, Any]] = json.loads(rem_path.read_text(encoding="utf-8"))
    cvd_cases: list[dict[str, Any]] = json.loads(cvd_path.read_text(encoding="utf-8"))
    ux_cases: list[dict[str, Any]] = json.loads(ux_path.read_text(encoding="utf-8"))

    cat_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"total": 0, "achieved": 0, "dl": [], "dc": [], "dh": []}
    )
    latencies_ms: list[float] = []
    t_start = time.perf_counter()

    for case in rem_cases:
        c0 = time.perf_counter()
        res = remediate_oklch(
            case["fg_hex"],
            case["bg_hex"],
            target_wcag=float(case["target_wcag"]),
            target_apca=float(case["target_apca"]),
            lock_chroma=bool(case["lock_chroma"]),
        )
        latencies_ms.append((time.perf_counter() - c0) * 1000.0)
        st = cat_stats[case["category"]]
        st["total"] += 1
        if res.achieved:
            st["achieved"] += 1
        st["dl"].append(abs(res.delta_l))
        st["dc"].append(abs(res.delta_c))
        st["dh"].append(abs(res.delta_h))

    rem_elapsed_s = time.perf_counter() - t_start

    cvd_by_kind: dict[str, dict[str, int]] = defaultdict(
        lambda: {"palettes": 0, "pairs": 0, "distinguishable": 0}
    )
    for pal in cvd_cases:
        rep = audit_cvd_palette(pal["tokens"], min_delta_e=float(pal["min_delta_e"]))
        st = cvd_by_kind[pal["kind"]]
        st["palettes"] += 1
        st["pairs"] += rep.total_mode_pairs
        st["distinguishable"] += rep.distinguishable_pairs

    ux_passed = 0
    ux_failed = 0
    for item in ux_cases:
        req = UxAuditRequest.model_validate(
            {k: v for k, v in item.items() if k not in ("audit_id", "component", "surface")}
        )
        resp = audit_ux_components(req)
        if resp.passed:
            ux_passed += 1
        else:
            ux_failed += 1

    total_rem = sum(v["total"] for v in cat_stats.values())
    total_ach = sum(v["achieved"] for v in cat_stats.values())
    all_dl = [x for v in cat_stats.values() for x in v["dl"]]
    all_dc = [x for v in cat_stats.values() for x in v["dc"]]

    summary: dict[str, Any] = {
        "remediation": {
            "total_pairs": total_rem,
            "achieved_pairs": total_ach,
            "overall_pass_rate": round(total_ach / max(1, total_rem), 4),
            "mean_abs_delta_l": round(statistics.mean(all_dl), 4),
            "p95_abs_delta_l": round(_percentile(all_dl, 95.0), 4),
            "mean_abs_delta_c": round(statistics.mean(all_dc), 4),
            "p95_abs_delta_c": round(_percentile(all_dc, 95.0), 4),
            "p50_latency_ms": round(_percentile(latencies_ms, 50.0), 4),
            "p95_latency_ms": round(_percentile(latencies_ms, 95.0), 4),
            "throughput_pairs_per_sec": round(total_rem / max(1e-6, rem_elapsed_s), 1),
            "by_category": {
                cat: {
                    "total": st["total"],
                    "achieved": st["achieved"],
                    "pass_rate": round(st["achieved"] / max(1, st["total"]), 4),
                    "mean_abs_delta_l": round(statistics.mean(st["dl"]), 4),
                    "mean_abs_delta_c": round(statistics.mean(st["dc"]), 4),
                    "mean_abs_delta_h": round(statistics.mean(st["dh"]), 2),
                }
                for cat, st in sorted(cat_stats.items())
            },
        },
        "cvd_audit": {
            kind: {
                "palettes": st["palettes"],
                "total_mode_pairs": st["pairs"],
                "distinguishable_pairs": st["distinguishable"],
                "separation_rate": round(st["distinguishable"] / max(1, st["pairs"]), 4),
            }
            for kind, st in sorted(cvd_by_kind.items())
        },
        "ux_component_audits": {
            "total": len(ux_cases),
            "passed": ux_passed,
            "failed": ux_failed,
        },
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2),
    }

    out_dir = ROOT / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "benchmark_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
