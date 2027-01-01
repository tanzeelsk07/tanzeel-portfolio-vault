#!/usr/bin/env python3
"""Run reproducible 4-pillar benchmarks: Triage/SLA, Compliance, Attribution/SRM, DuckDB latency."""

from __future__ import annotations

import json
import resource
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ecom_ops.marketing import analyze_ab_test, audit_marketing_copy, compute_attribution  # noqa: E402
from ecom_ops.schemas import (  # noqa: E402
    AbTestRequest,
    AttributionModel,
    AttributionRequest,
    CopyAuditRequest,
    JourneyInput,
    RefundCaseRequest,
    SlaTicketInput,
    TicketIntent,
    TriageRequest,
)
from ecom_ops.support import classify_ticket, evaluate_refund_case, predict_sla_breach  # noqa: E402
from ecom_ops.warehouse import OpsWarehouse  # noqa: E402


def _pct(vals: list[float], p: float) -> float:
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 4)


def _binary_metrics(tp: int, fp: int, fn: int, tn: int) -> dict[str, float]:
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "fpr": round(fpr, 4)}


def main() -> int:
    data_dir = ROOT / "data"
    policies_dir = ROOT / "policies"
    orders = json.loads((data_dir / "orders_sample.json").read_text(encoding="utf-8"))
    tickets = json.loads((data_dir / "support_tickets_sample.json").read_text(encoding="utf-8"))
    journeys = json.loads((data_dir / "marketing_journeys_sample.json").read_text(encoding="utf-8"))
    comp = json.loads((data_dir / "compliance_cases.json").read_text(encoding="utf-8"))

    # Pillar 1: Ticket Intent Macro-F1 & SLA Breach Recall/F1
    per_cls_tp: dict[str, int] = defaultdict(int)
    per_cls_fp: dict[str, int] = defaultdict(int)
    per_cls_fn: dict[str, int] = defaultdict(int)
    sla_tp = sla_fp = sla_fn = sla_tn = 0
    for t in tickets:
        pred_t = classify_ticket(
            TriageRequest(
                ticket_id=t["ticket_id"], subject=t["subject"], body=t["body"],
                customer_tier=t["customer_tier"], order_value_inr=t["order_value_inr"],
            )
        )
        gt = str(t["expected_intent"])
        pr = pred_t.intent.value
        if pr == gt:
            per_cls_tp[gt] += 1
        else:
            per_cls_fp[pr] += 1
            per_cls_fn[gt] += 1

        pred_s = predict_sla_breach(
            SlaTicketInput(
                ticket_id=t["ticket_id"], customer_tier=t["customer_tier"],
                intent=TicketIntent(pr), age_hours=t["age_hours"],
                backlog_load_ratio=t["backlog_load_ratio"],
                order_value_inr=t["order_value_inr"], historical_risk=t["historical_risk"],
            )
        )
        if pred_s.will_breach and t["expected_breach"]:
            sla_tp += 1
        elif pred_s.will_breach and not t["expected_breach"]:
            sla_fp += 1
        elif not pred_s.will_breach and t["expected_breach"]:
            sla_fn += 1
        else:
            sla_tn += 1

    cls_f1s: list[float] = []
    for intent in TicketIntent:
        k = intent.value
        m = _binary_metrics(per_cls_tp[k], per_cls_fp[k], per_cls_fn[k], 0)
        cls_f1s.append(m["f1"])
    macro_f1 = round(sum(cls_f1s) / len(cls_f1s), 4)
    sla_metrics = _binary_metrics(sla_tp, sla_fp, sla_fn, sla_tn)

    # Pillar 2: Consumer Rights Refund + Marketing Copy Compliance
    c_tp = c_fp = c_fn = c_tn = 0
    for r in comp["refund_cases"]:
        exp_viol = not bool(r["expect_compliant"])
        res_r = evaluate_refund_case(
            RefundCaseRequest.model_validate({k: v for k, v in r.items() if k != "expect_compliant"}),
            policies_dir,
        )
        pred_viol = not res_r.sla_compliant
        if pred_viol and exp_viol:
            c_tp += 1
        elif pred_viol and not exp_viol:
            c_fp += 1
        elif not pred_viol and exp_viol:
            c_fn += 1
        else:
            c_tn += 1
    for cp in comp["copy_cases"]:
        exp_viol = not bool(cp["expect_compliant"])
        res_c = audit_marketing_copy(CopyAuditRequest(copy_id=cp["copy_id"], text=cp["text"]), policies_dir)
        pred_viol = not res_c.compliant
        if pred_viol and exp_viol:
            c_tp += 1
        elif pred_viol and not exp_viol:
            c_fp += 1
        elif not pred_viol and exp_viol:
            c_fn += 1
        else:
            c_tn += 1
    comp_metrics = _binary_metrics(c_tp, c_fp, c_fn, c_tn)

    # Pillar 3: Attribution Revenue Conservation + SRM Detection
    j_models = [JourneyInput.model_validate(j) for j in journeys]
    max_err = 0.0
    for model in AttributionModel:
        out = compute_attribution(AttributionRequest(model=model, journeys=j_models))
        max_err = max(max_err, out.conservation_error)

    ab_t0 = time.perf_counter()
    srm_tp = srm_fp = srm_fn = srm_tn = 0
    for i in range(40):
        inject_srm = i % 2 == 0
        c_vis = 5000 if not inject_srm else 4700
        t_vis = 5000 if not inject_srm else 5300
        res_ab = analyze_ab_test(AbTestRequest(control_visitors=c_vis, control_conversions=250, treatment_visitors=t_vis, treatment_conversions=310))
        if res_ab.srm_detected and inject_srm:
            srm_tp += 1
        elif res_ab.srm_detected and not inject_srm:
            srm_fp += 1
        elif not res_ab.srm_detected and inject_srm:
            srm_fn += 1
        else:
            srm_tn += 1
    ab_elapsed_ms = round((time.perf_counter() - ab_t0) * 1000.0, 2)

    # Pillar 4: DuckDB + SQLite Query Latency
    query_stats: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as tmp:
        wh = OpsWarehouse(Path(tmp) / "bench.db", sql_dir=ROOT / "sql")
        wh.insert_orders(orders)
        flat_tps: list[dict[str, Any]] = []
        for j in journeys:
            for idx, tp in enumerate(j["touchpoints"]):
                flat_tps.append({
                    "journey_id": j["journey_id"],
                    "touch_order": idx,
                    "channel": tp["channel"],
                    "days_before_conversion": tp["days_before_conversion"],
                    "conversion_revenue_inr": j["conversion_revenue_inr"],
                })
        wh.insert_touchpoints(flat_tps)
        for model_name in ("cohort_retention", "rfm_segmentation", "unit_economics", "multi_touch_attribution"):
            lats: list[float] = []
            for _ in range(5):
                q0 = time.perf_counter()
                rows = wh.run_duckdb_analytics(model_name)
                lats.append((time.perf_counter() - q0) * 1000.0)
            query_stats[model_name] = {
                "rows_returned": len(rows),
                "p50_ms": _pct(lats, 50.0),
                "p95_ms": _pct(lats, 95.0),
            }

    summary = {
        "pillar_1_support_triage_and_sla": {
            "tickets_evaluated": len(tickets),
            "intent_macro_f1": macro_f1,
            "sla_breach": sla_metrics,
        },
        "pillar_2_compliance": {
            "cases_evaluated": len(comp["refund_cases"]) + len(comp["copy_cases"]),
            "metrics": comp_metrics,
        },
        "pillar_3_attribution_and_ab": {
            "journeys_evaluated": len(journeys),
            "models_checked": len(list(AttributionModel)),
            "max_conservation_error": max_err,
            "srm_detection": _binary_metrics(srm_tp, srm_fp, srm_fn, srm_tn),
            "ab_40_runs_elapsed_ms": ab_elapsed_ms,
        },
        "pillar_4_duckdb_query_latency": query_stats,
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2),
    }

    out_dir = ROOT / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "benchmark_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
