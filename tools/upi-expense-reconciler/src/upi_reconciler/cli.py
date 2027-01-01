"""Unified CLI supporting legacy flags (--upi/--bank) and modern subcommands."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .config import get_settings
from .engine.matcher import ReconciliationEngine, evaluate_against_ground_truth
from .generator import generate_dataset
from .parsers import parse_bank_file, parse_upi_file
from .quality import profile_parse_result, scorecard_to_markdown
from .reporters import export_report
from .schemas import ReconciliationConfigSchema
from .storage.sqlite_ledger import save_to_sqlite

_SUBCOMMANDS = frozenset({"reconcile", "profile", "benchmark", "analytics", "serve", "openapi"})


def _run_reconcile(args: argparse.Namespace) -> int:
    upi_res = parse_upi_file(Path(args.upi), institution=args.upi_institution)
    bank_res = parse_bank_file(Path(args.bank), institution=args.bank_institution)
    cfg = ReconciliationConfigSchema(
        duplicate_window_minutes=args.dup_window,
        rounding_tolerance_inr=args.tolerance,
        high_value_threshold_inr=args.high_value,
        enable_split_matching=args.enable_advanced,
        enable_fuzzy_matching=args.enable_advanced,
    )
    report = ReconciliationEngine(cfg).run(
        upi_res.records,
        bank_res.records,
        batch_label=args.label,
        quarantined_upi=len(upi_res.quarantined),
        quarantined_bank=len(bank_res.quarantined),
    )
    if args.db:
        save_to_sqlite(Path(args.db), upi_res.records, bank_res.records, report)
    output, _ = export_report(report, args.format)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
    else:
        print(output, end="" if output.endswith("\n") else "\n")
    if args.fail_on_critical and any(f.severity == "CRITICAL" for f in report.findings):
        return 2
    return 0


def _run_profile(args: argparse.Namespace) -> int:
    target = Path(args.file)
    res = parse_bank_file(target, institution=args.institution) if args.kind == "bank" else parse_upi_file(target, institution=args.institution)
    card = profile_parse_result(res)
    output = card.model_dump_json(indent=2) if args.format == "json" else scorecard_to_markdown(card)
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
    else:
        print(output)
    return 0


def _run_benchmark(args: argparse.Namespace) -> int:
    ds = generate_dataset(num_transactions=args.rows, seed=args.seed, anomaly_rate=args.anomaly_rate)
    cfg = ReconciliationConfigSchema(enable_split_matching=False, enable_fuzzy_matching=False)
    report = ReconciliationEngine(cfg).run(ds.upi_rows, ds.bank_rows, batch_label=f"bench-{args.rows}")
    scores = evaluate_against_ground_truth(report, ds.ground_truth)
    payload = {
        "rows_upi": len(ds.upi_rows),
        "rows_bank": len(ds.bank_rows),
        "processing_ms": report.summary["processing_ms"],
        "rows_per_sec": report.summary["rows_per_sec"],
        "match_rate": report.summary["match_rate"],
        "findings_count": report.summary["findings_count"],
        "evaluation": scores,
    }
    print(json.dumps(payload, indent=2))
    return 0


def _run_analytics(args: argparse.Namespace) -> int:
    from .storage.duckdb_warehouse import DuckDBWarehouse

    wh = DuckDBWarehouse(
        sqlite_path=Path(args.db) if args.db else None,
        upi_parquet=Path(args.upi_parquet) if args.upi_parquet else None,
        bank_parquet=Path(args.bank_parquet) if args.bank_parquet else None,
    )
    query_map = {
        "cashflow": wh.cashflow_monthly,
        "merchants": wh.top_merchants,
        "categories": wh.category_cohorts,
        "sla": wh.bank_sla_percentiles,
        "anomalies": wh.anomaly_cohorts,
    }
    data = query_map[args.query]()
    print(json.dumps(data, indent=2, default=str))
    return 0


def _run_openapi(args: argparse.Namespace) -> int:
    from .api.app import create_app

    app = create_app()
    spec = json.dumps(app.openapi(), indent=2)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(spec + "\n", encoding="utf-8")
    else:
        print(spec)
    return 0


def _run_serve(args: argparse.Namespace) -> int:
    from .api.server import run_server

    run_server(host=args.host, port=args.port)
    return 0


def _build_legacy_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="upi-reconcile", description="Indian UPI & bank settlement reconciler.")
    p.add_argument("--upi", required=True, help="Path to UPI CSV/TSV/JSON export.")
    p.add_argument("--bank", required=True, help="Path to bank settlement CSV/TSV/JSON export.")
    p.add_argument("--upi-institution", default="auto")
    p.add_argument("--bank-institution", default="auto")
    p.add_argument("--db", help="Optional SQLite ledger DB path.")
    p.add_argument("--format", choices=["json", "csv", "md", "html"], default="md")
    p.add_argument("--out", help="Write report output to file.")
    p.add_argument("--label", default="cli-batch")
    p.add_argument("--dup-window", type=int, default=30)
    p.add_argument("--tolerance", type=float, default=0.05)
    p.add_argument("--high-value", type=float, default=10_000.0)
    p.add_argument("--enable-advanced", action="store_true", help="Enable split-payment and fuzzy window stages.")
    p.add_argument("--fail-on-critical", action="store_true", help="Exit 2 when any CRITICAL finding is detected.")
    return p


def _build_subcommand_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="upi-reconcile", description="Indian UPI & bank settlement reconciliation CLI.")
    sub = p.add_subparsers(dest="command", required=True)

    rec = sub.add_parser("reconcile", help="Reconcile UPI and bank exports.")
    rec.add_argument("--upi", required=True)
    rec.add_argument("--bank", required=True)
    rec.add_argument("--upi-institution", default="auto")
    rec.add_argument("--bank-institution", default="auto")
    rec.add_argument("--db")
    rec.add_argument("--format", choices=["json", "csv", "md", "html"], default="md")
    rec.add_argument("--out")
    rec.add_argument("--label", default="cli-batch")
    rec.add_argument("--dup-window", type=int, default=30)
    rec.add_argument("--tolerance", type=float, default=0.05)
    rec.add_argument("--high-value", type=float, default=10_000.0)
    rec.add_argument("--enable-advanced", action="store_true")
    rec.add_argument("--fail-on-critical", action="store_true")
    rec.set_defaults(handler=_run_reconcile)

    prof = sub.add_parser("profile", help="Run automated data-quality profiler on a statement.")
    prof.add_argument("--file", required=True)
    prof.add_argument("--kind", choices=["upi", "bank"], default="upi")
    prof.add_argument("--institution", default="auto")
    prof.add_argument("--format", choices=["json", "md"], default="md")
    prof.add_argument("--out")
    prof.set_defaults(handler=_run_profile)

    bench = sub.add_parser("benchmark", help="Run synthetic throughput & Precision/Recall/F1 benchmark.")
    bench.add_argument("--rows", type=int, default=10_000)
    bench.add_argument("--seed", type=int, default=42)
    bench.add_argument("--anomaly-rate", type=float, default=0.04)
    bench.set_defaults(handler=_run_benchmark)

    ana = sub.add_parser("analytics", help="Execute DuckDB warehouse analytical queries.")
    ana.add_argument("--query", choices=["cashflow", "merchants", "categories", "sla", "anomalies"], required=True)
    ana.add_argument("--db")
    ana.add_argument("--upi-parquet")
    ana.add_argument("--bank-parquet")
    ana.set_defaults(handler=_run_analytics)

    oapi = sub.add_parser("openapi", help="Export OpenAPI 3.1 schema JSON from FastAPI app.")
    oapi.add_argument("--out")
    oapi.set_defaults(handler=_run_openapi)

    srv = sub.add_parser("serve", help="Run the FastAPI REST server via uvicorn.")
    cfg = get_settings()
    srv.add_argument("--host", default=cfg.host)
    srv.add_argument("--port", type=int, default=cfg.port)
    srv.set_defaults(handler=_run_serve)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    if raw_args and raw_args[0] in _SUBCOMMANDS:
        ns = _build_subcommand_parser().parse_args(raw_args)
        handler = ns.handler
        return int(handler(ns))
    ns = _build_legacy_parser().parse_args(raw_args)
    return _run_reconcile(ns)


if __name__ == "__main__":
    raise SystemExit(main())
