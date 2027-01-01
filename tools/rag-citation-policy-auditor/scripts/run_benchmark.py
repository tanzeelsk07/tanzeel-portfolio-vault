#!/usr/bin/env python3
"""Reproducible per-language (EN/HI/MR/Hinglish) benchmark reporting P, R, F1, FPR, latency, and failure causes."""

from __future__ import annotations

import json
import statistics
import sys
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rag_auditor.generator import LANGUAGES, SCENARIOS, generate_multilingual_suite  # noqa: E402
from rag_auditor.pipeline import default_policy_engine, run_audit  # noqa: E402
from rag_auditor.schemas import AuditRequest, LanguageCode  # noqa: E402


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def main() -> int:
    data_path = ROOT / "data" / "multilingual_benchmark.json"
    if data_path.is_file():
        doc = json.loads(data_path.read_text(encoding="utf-8"))
        cases = doc["cases"]
    else:
        raw = generate_multilingual_suite(per_lang_per_scenario=12, seed=202604, include_hard_cases=True)
        cases = [
            {
                "case_id": c.case_id,
                "language": c.language.value,
                "scenario": c.scenario,
                "expected_flagged": c.expected_flagged,
                "policy_packs": list(c.policy_packs),
                "document_ref": c.document_ref,
                "source_text": c.source_text,
                "answer_text": c.answer_text,
            }
            for c in raw
        ]

    engine = default_policy_engine(ROOT / "policies")
    lang_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0, "tn": 0})
    scenario_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})
    fp_causes: Counter[str] = Counter()
    fn_causes: Counter[str] = Counter()
    latencies_ms: list[float] = []

    tracemalloc.start()
    t_wall0 = time.perf_counter()

    for c in cases:
        req = AuditRequest(
            source_text=str(c["source_text"]),
            answer_text=str(c["answer_text"]),
            policy_packs=list(c["policy_packs"]),
            language=LanguageCode(str(c["language"])),
            persist=False,
            document_ref=str(c.get("document_ref", "")),
        )
        t0 = time.perf_counter()
        res = run_audit(req, policy_engine=engine, record_metrics=False)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        pred_flagged = res.summary.compliance_status != "PASS"
        expected_flagged = bool(c["expected_flagged"])
        lang = str(c["language"])
        scen = str(c["scenario"])
        st = lang_counts[lang]
        sc = scenario_counts[scen]
        sc["total"] += 1

        if expected_flagged and pred_flagged:
            st["tp"] += 1
            sc["correct"] += 1
        elif not expected_flagged and pred_flagged:
            st["fp"] += 1
            v = res.claims[0].verdict.value if res.claims else "EMPTY"
            fp_causes[f"{lang}:{scen}:{v}"] += 1
        elif expected_flagged and not pred_flagged:
            st["fn"] += 1
            fn_causes[f"{lang}:{scen}:PASS"] += 1
        else:
            st["tn"] += 1
            sc["correct"] += 1

    wall_s = max(1e-6, time.perf_counter() - t_wall0)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    latencies_ms.sort()

    per_lang: dict[str, dict[str, object]] = {}
    tot_tp = tot_fp = tot_fn = tot_tn = 0
    for lang_enum in LANGUAGES:
        lg = lang_enum.value
        st = lang_counts[lg]
        tp, fp, fn, tn = st["tp"], st["fp"], st["fn"], st["tn"]
        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        tot_tn += tn
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = 2 * prec * rec / max(1e-9, prec + rec)
        fpr = fp / max(1, fp + tn)
        per_lang[lg] = {
            "total": tp + fp + fn + tn,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "fpr": round(fpr, 4),
        }

    ov_prec = tot_tp / max(1, tot_tp + tot_fp)
    ov_rec = tot_tp / max(1, tot_tp + tot_fn)
    ov_f1 = 2 * ov_prec * ov_rec / max(1e-9, ov_prec + ov_rec)
    ov_fpr = tot_fp / max(1, tot_fp + tot_tn)

    per_scenario = {
        scen: {
            "total": scenario_counts[scen]["total"],
            "correct": scenario_counts[scen]["correct"],
            "accuracy": round(scenario_counts[scen]["correct"] / max(1, scenario_counts[scen]["total"]), 4),
        }
        for scen in SCENARIOS
    }

    report = {
        "benchmark_version": "3.0.0",
        "total_cases": len(cases),
        "throughput_rps": round(len(cases) / wall_s, 1),
        "latency_mean_ms": round(statistics.fmean(latencies_ms), 4),
        "latency_p50_ms": round(_percentile(latencies_ms, 50), 4),
        "latency_p95_ms": round(_percentile(latencies_ms, 95), 4),
        "latency_p99_ms": round(_percentile(latencies_ms, 99), 4),
        "peak_memory_mb": round(peak_bytes / (1024 * 1024), 2),
        "overall": {
            "tp": tot_tp,
            "fp": tot_fp,
            "fn": tot_fn,
            "tn": tot_tn,
            "precision": round(ov_prec, 4),
            "recall": round(ov_rec, 4),
            "f1": round(ov_f1, 4),
            "fpr": round(ov_fpr, 4),
        },
        "per_language": per_lang,
        "per_scenario": per_scenario,
        "fp_causes": dict(fp_causes.most_common(12)),
        "fn_causes": dict(fn_causes.most_common(12)),
    }

    out_dir = ROOT / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "benchmark_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
