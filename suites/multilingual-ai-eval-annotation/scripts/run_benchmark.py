#!/usr/bin/env python3
"""Run reproducible 3-pillar benchmarks: IAA/drift, Coding-AI grader, and EN/HI/MR parity."""

from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_eval_suite.annotation import (  # noqa: E402
    compute_confusion_metrics,
    compute_iaa_summary,
    detect_annotator_drift,
    rank_pairwise_votes,
)
from ai_eval_suite.coding_grader import compute_pass_at_k, grade_submission  # noqa: E402
from ai_eval_suite.multilingual import audit_multilingual  # noqa: E402
from ai_eval_suite.schemas import CodeGradeRequest, MultilingualAuditRequest, PairwiseVoteInput  # noqa: E402


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 4)


def main() -> int:
    data_dir = ROOT / "data"
    votes_raw = json.loads((data_dir / "pairwise_rlhf_votes.json").read_text(encoding="utf-8"))
    iaa_raw = json.loads((data_dir / "iaa_cohorts_and_drift.json").read_text(encoding="utf-8"))
    code_raw = json.loads((data_dir / "coding_grader_suite.json").read_text(encoding="utf-8"))
    ml_raw = json.loads((data_dir / "multilingual_parity_fixtures.json").read_text(encoding="utf-8"))

    # Pillar 1: IAA & Drift + Bradley-Terry/Elo Leaderboard
    t0 = time.perf_counter()
    cohort_results: dict[str, Any] = {}
    for name, matrix in iaa_raw["cohorts"].items():
        res = compute_iaa_summary(matrix, metric_mode="ordinal")
        cohort_results[name] = {
            "cohen_mean": res.cohens_kappa_pairwise_mean,
            "fleiss_kappa": res.fleiss_kappa,
            "krippendorff_alpha_ordinal": res.krippendorff_alpha,
            "interpretation": res.interpretation,
        }
    ann_health = iaa_raw["annotator_health"]
    alerts = detect_annotator_drift(
        {k: float(v["accuracy"]) for k, v in ann_health.items()},
        {k: float(v["median_dwell_s"]) for k, v in ann_health.items()},
    )
    flagged_ids = {str(a["annotator_id"]) for a in alerts}
    expected_ids = set(iaa_raw["expected_drift_ids"])
    tp = len(flagged_ids & expected_ids)
    fp = len(flagged_ids - expected_ids)
    fn = len(expected_ids - flagged_ids)
    tn = len(set(ann_health) - (flagged_ids | expected_ids))
    drift_metrics = compute_confusion_metrics(tp, fp, fn, tn)

    votes = [PairwiseVoteInput.model_validate(v) for v in votes_raw]
    lb = rank_pairwise_votes(votes)
    p1_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    # Pillar 2: Coding-AI Grader Suite (with isolated Python sandbox + timeouts)
    c_lat: list[float] = []
    c_tp = c_fp = c_fn = c_tn = 0
    timeouts = 0
    for item in code_raw[:40]:
        s0 = time.perf_counter()
        rep = grade_submission(
            CodeGradeRequest(
                submission_id=item["submission_id"],
                language=item["language"],
                code=item["code"],
                test_code=item["test_code"] or None,
                timeout_s=0.35,
                run_sandbox=bool(item["run_sandbox"]),
            )
        )
        c_lat.append((time.perf_counter() - s0) * 1000.0)
        if rep.timed_out:
            timeouts += 1
        pred_pass = rep.passed
        exp_pass = bool(item["expected_pass"])
        if pred_pass and exp_pass:
            c_tp += 1
        elif pred_pass and not exp_pass:
            c_fp += 1
        elif not pred_pass and exp_pass:
            c_fn += 1
        else:
            c_tn += 1
    coding_metrics = compute_confusion_metrics(c_tp, c_fp, c_fn, c_tn)

    # Pillar 3: Multilingual EN/HI/MR/Code-Mixed Parity Suite
    m_lat: list[float] = []
    m_tp = m_fp = m_fn = m_tn = 0
    cmis_src: list[float] = []
    cmis_tgt: list[float] = []
    for item in ml_raw:
        m0 = time.perf_counter()
        rep_ml = audit_multilingual(
            MultilingualAuditRequest(source_text=item["source_text"], target_text=item["target_text"])
        )
        m_lat.append((time.perf_counter() - m0) * 1000.0)
        cmis_src.append(rep_ml.source.cmi_score)
        if rep_ml.target is not None:
            cmis_tgt.append(rep_ml.target.cmi_score)
        pred_ok = (rep_ml.parity_score or 0.0) >= 0.75
        exp_ok = bool(item["expect_parity_ok"])
        if pred_ok and exp_ok:
            m_tp += 1
        elif pred_ok and not exp_ok:
            m_fp += 1
        elif not pred_ok and exp_ok:
            m_fn += 1
        else:
            m_tn += 1
    ml_metrics = compute_confusion_metrics(m_tp, m_fp, m_fn, m_tn)

    summary = {
        "pillar_1_iaa_and_rlhf": {
            "cohorts": cohort_results,
            "drift_detection": drift_metrics,
            "pairwise_votes": len(votes),
            "leaderboard_top": lb.models[0].model_dump() if lb.models else None,
            "elapsed_ms": p1_ms,
        },
        "pillar_2_coding_grader": {
            "cases_evaluated": 40,
            "timeouts_caught": timeouts,
            "metrics": coding_metrics,
            "pass_at_1_sample": compute_pass_at_k(40, c_tp, 1),
            "pass_at_3_sample": compute_pass_at_k(40, c_tp, 3),
            "p50_latency_ms": _pct(c_lat, 50.0),
            "p95_latency_ms": _pct(c_lat, 95.0),
        },
        "pillar_3_multilingual_parity": {
            "pairs_evaluated": len(ml_raw),
            "metrics": ml_metrics,
            "avg_source_cmi": round(sum(cmis_src) / max(1, len(cmis_src)), 2),
            "avg_target_cmi": round(sum(cmis_tgt) / max(1, len(cmis_tgt)), 2),
            "p50_latency_ms": _pct(m_lat, 50.0),
            "p95_latency_ms": _pct(m_lat, 95.0),
        },
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2),
    }

    out_dir = ROOT / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "benchmark_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
