"""Command-line interface for ecommerce-ops-marketing-analytics."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import get_settings
from .marketing import (
    analyze_ab_test,
    audit_marketing_copy,
    compute_attribution,
    compute_unit_economics,
)
from .schemas import (
    AbTestRequest,
    AttributionRequest,
    CopyAuditRequest,
    RefundCaseRequest,
    TriageRequest,
    UnitEconomicsRequest,
)
from .support import classify_ticket, evaluate_refund_case


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ecom-ops", description="E-Commerce ops, SLA, Consumer Rights, Attribution & A/B CLI.")
    sub = ap.add_subparsers(dest="command", required=True)

    p_tr = sub.add_parser("triage", help="Classify support ticket intent and urgency.")
    p_tr.add_argument("--body", required=True)
    p_tr.add_argument("--tier", default="standard")
    p_tr.add_argument("--value", type=float, default=0.0)

    p_rf = sub.add_parser("refund-check", help="Evaluate Consumer Rights refund case JSON.")
    p_rf.add_argument("--file", required=True, type=Path)

    p_cp = sub.add_parser("compliance", help="Audit marketing copy text.")
    p_cp.add_argument("--text", required=True)

    p_at = sub.add_parser("attribute", help="Run multi-touch attribution on journeys JSON.")
    p_at.add_argument("--file", required=True, type=Path)

    p_ab = sub.add_parser("ab-test", help="Run frequentist + Bayesian + SRM A/B analysis.")
    p_ab.add_argument("--c-vis", type=int, required=True)
    p_ab.add_argument("--c-conv", type=int, required=True)
    p_ab.add_argument("--t-vis", type=int, required=True)
    p_ab.add_argument("--t-conv", type=int, required=True)

    p_ue = sub.add_parser("unit-economics", help="Compute CM1/CM2/CM3, CAC, and LTV.")
    p_ue.add_argument("--gross", type=float, required=True)
    p_ue.add_argument("--cogs", type=float, default=0.0)
    p_ue.add_argument("--shipping", type=float, default=0.0)
    p_ue.add_argument("--mkt", type=float, default=0.0)
    p_ue.add_argument("--customers", type=int, default=1)

    p_oa = sub.add_parser("openapi", help="Export OpenAPI 3.1 schema.")
    p_oa.add_argument("--out", type=Path, default=None)

    p_srv = sub.add_parser("serve", help="Run FastAPI server.")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8006)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    cfg = get_settings()
    if args.command == "triage":
        print(classify_ticket(TriageRequest(body=args.body, customer_tier=args.tier, order_value_inr=args.value)).model_dump_json(indent=2))
        return 0
    if args.command == "refund-check":
        payload = json.loads(args.file.read_text(encoding="utf-8"))
        print(evaluate_refund_case(RefundCaseRequest.model_validate(payload), cfg.policies_dir).model_dump_json(indent=2))
        return 0
    if args.command == "compliance":
        print(audit_marketing_copy(CopyAuditRequest(text=args.text), cfg.policies_dir).model_dump_json(indent=2))
        return 0
    if args.command == "attribute":
        payload = json.loads(args.file.read_text(encoding="utf-8"))
        print(compute_attribution(AttributionRequest.model_validate(payload)).model_dump_json(indent=2))
        return 0
    if args.command == "ab-test":
        ab_req = AbTestRequest(
            control_visitors=args.c_vis,
            control_conversions=args.c_conv,
            treatment_visitors=args.t_vis,
            treatment_conversions=args.t_conv,
        )
        print(analyze_ab_test(ab_req).model_dump_json(indent=2))
        return 0
    if args.command == "unit-economics":
        ue_req = UnitEconomicsRequest(
            gross_revenue_inr=args.gross,
            cogs_inr=args.cogs,
            shipping_inr=args.shipping,
            marketing_spend_inr=args.mkt,
            new_customers=args.customers,
        )
        print(compute_unit_economics(ue_req).model_dump_json(indent=2))
        return 0
    if args.command == "openapi":
        from .api.app import create_app

        spec = json.dumps(create_app().openapi(), indent=2) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(spec, encoding="utf-8")
        else:
            print(spec, end="")
        return 0
    if args.command == "serve":
        import uvicorn

        from .api.app import create_app

        uvicorn.run(create_app(), host=args.host, port=args.port)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
