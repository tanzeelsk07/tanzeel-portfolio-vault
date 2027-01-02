"""Run honest 3-pillar benchmarks: telemetry hitch/bottleneck, C++/Verse rubric, and regression CI."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ue5_qa.generator import generate_frames  # noqa: E402
from ue5_qa.regression.comparator import compare_builds  # noqa: E402
from ue5_qa.rubric_grader.grader import grade_submission  # noqa: E402
from ue5_qa.schemas import FrameSample, RubricLanguage  # noqa: E402
from ue5_qa.telemetry.analyzer import analyze_frames, classify_bottleneck  # noqa: E402


def _prf(tp: int, fp: int, fn: int) -> dict[str, float]:
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}


def main() -> None:
    data_dir = ROOT / "data"
    raw_traces = json.loads((data_dir / "benchmark_traces.json").read_text(encoding="utf-8"))
    corpus = json.loads((data_dir / "rubric_corpus.json").read_text(encoding="utf-8"))

    # Pillar 1: Telemetry hitch detection & bottleneck classification accuracy.
    label_map = {
        "gamethread_bound": "GameThread",
        "renderthread_bound": "RenderThread",
        "rhi_bound": "RHI",
        "gpu_bound": "GPU",
        "mixed_bound": "Mixed",
    }
    total_frames = 0
    correct_bneck = 0
    total_bneck = 0
    t0 = time.perf_counter()
    for name, items in raw_traces.items():
        frames = [FrameSample.model_validate(x) for x in items]
        total_frames += len(frames)
        if name in label_map:
            expected = label_map[name]
            for frame in frames:
                total_bneck += 1
                if classify_bottleneck(frame) == expected:
                    correct_bneck += 1
        analyze_frames(frames, build_id=name)
    elapsed = max(1e-6, time.perf_counter() - t0)
    throughput_fps = total_frames / elapsed

    hitch_frames = [FrameSample.model_validate(x) for x in raw_traces["hitchy_combat"]]
    hitch_rep = analyze_frames(hitch_frames, build_id="hitchy_combat")
    predicted_hitch_idx = {h.frame_index for h in hitch_rep.hitches}
    truth_hitch_idx = {
        f.frame_index
        for f in hitch_frames
        if f.gc_pause_ms >= 8.0 or f.pso_compiles > 0 or f.overdraw_ratio > 3.5 or f.frame_time_ms >= 20.84
    }
    h_tp = len(predicted_hitch_idx & truth_hitch_idx)
    h_fp = len(predicted_hitch_idx - truth_hitch_idx)
    h_fn = len(truth_hitch_idx - predicted_hitch_idx)

    # Pillar 2: C++ & Verse static rubric grader on realistic tricky corpus.
    r_tp = r_fp = r_fn = r_tn = 0
    failures: list[str] = []
    latencies_ms: list[float] = []
    for item in corpus:
        lang: RubricLanguage = "verse" if item["language"] == "verse" else "cpp"
        expected_bad = bool(item["expected_defect"])
        st = time.perf_counter()
        rep = grade_submission(str(item["code"]), lang, filename=str(item["id"]))
        latencies_ms.append((time.perf_counter() - st) * 1000.0)
        pred_bad = len(rep.findings) > 0
        if expected_bad and pred_bad:
            r_tp += 1
        elif not expected_bad and pred_bad:
            r_fp += 1
            failures.append(f"FP {item['id']}: {item['note']} -> {[f.rule_id for f in rep.findings]}")
        elif expected_bad and not pred_bad:
            r_fn += 1
            failures.append(f"FN {item['id']}: {item['note']}")
        else:
            r_tn += 1
    latencies_ms.sort()
    rubric_fpr = r_fp / (r_fp + r_tn) if (r_fp + r_tn) else 0.0

    # Pillar 3: Build Regression CI Gate (12 genuine regressions vs 12 noisy healthy builds).
    reg_tp = reg_fp = reg_fn = reg_tn = 0
    for i in range(12):
        base = analyze_frames(generate_frames(300, scenario="balanced", seed=100 + i), build_id=f"base-{i}")
        noisy = analyze_frames(generate_frames(300, scenario="balanced", seed=200 + i), build_id=f"noisy-{i}")
        bad = analyze_frames(generate_frames(300, scenario="regressed_candidate", seed=300 + i), build_id=f"bad-{i}")
        if compare_builds(base, bad).gate == "FAIL":
            reg_tp += 1
        else:
            reg_fn += 1
        if compare_builds(base, noisy).gate == "FAIL":
            reg_fp += 1
        else:
            reg_tn += 1

    results = {
        "pillar_1_telemetry": {
            "frames_processed": total_frames,
            "throughput_frames_per_sec": round(throughput_fps, 1),
            "bottleneck_accuracy": round(correct_bneck / max(1, total_bneck), 4),
            "hitch_detection": _prf(h_tp, h_fp, h_fn),
            "hitch_confusion": {"tp": h_tp, "fp": h_fp, "fn": h_fn},
        },
        "pillar_2_rubric_grader": {
            "corpus_size": len(corpus),
            **_prf(r_tp, r_fp, r_fn),
            "fpr": round(rubric_fpr, 4),
            "confusion": {"tp": r_tp, "fp": r_fp, "fn": r_fn, "tn": r_tn},
            "p50_ms": round(latencies_ms[len(latencies_ms) // 2], 4),
            "p95_ms": round(latencies_ms[int(len(latencies_ms) * 0.95)], 4),
            "documented_edge_failures": failures,
        },
        "pillar_3_regression_ci": {
            "pairs_tested": 24,
            "true_positive_catch_rate": round(reg_tp / 12.0, 4),
            "noisy_false_alarm_rate": round(reg_fp / 12.0, 4),
            "confusion": {"tp": reg_tp, "fp": reg_fp, "fn": reg_fn, "tn": reg_tn},
        },
    }

    out = data_dir / "benchmark_results.json"
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
