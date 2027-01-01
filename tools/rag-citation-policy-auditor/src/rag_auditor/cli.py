"""Command-line interface preserving legacy flags while exposing v3 subcommands."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .config import get_settings
from .engine import audit_document
from .pipeline import run_audit
from .policies import PolicyEngine
from .reports import render_html, render_markdown
from .schemas import AuditRequest, LanguageCode
from .storage import AuditStore


def _cmd_audit(args: argparse.Namespace) -> int:
    cfg = get_settings()
    src = args.source.read_text(encoding="utf-8")
    ans = args.answer.read_text(encoding="utf-8")
    packs = [p.strip() for p in args.policies.split(",") if p.strip()]
    store = AuditStore(cfg.sqlite_path, cfg.migrations_dir) if args.persist else None
    req = AuditRequest(
        source_text=src,
        answer_text=ans,
        policy_packs=packs,
        language=LanguageCode(args.language) if args.language else None,
        overlap_threshold=args.threshold,
        persist=args.persist,
        document_ref=args.doc_ref or args.answer.name,
    )
    res = run_audit(req, store=store)
    if args.format == "json":
        print(res.model_dump_json(indent=2))
    elif args.format == "html":
        print(render_html(res.model_dump()))
    else:
        print(render_markdown(res.model_dump()), end="")
    return 2 if res.summary.grounded_pct < args.min_grounded else (1 if res.summary.compliance_status == "BLOCK" and args.fail_on_block else 0)


def _cmd_policies(args: argparse.Namespace) -> int:
    cfg = get_settings()
    engine = PolicyEngine(cfg.policies_dir)
    if args.pack_id:
        pack = engine.get_pack(args.pack_id)
        print(pack.model_dump_json(indent=2))
    else:
        data = [
            {"pack_id": p.pack_id, "name": p.name, "rules": len(p.rules), "jurisdiction": p.jurisdiction}
            for p in engine.list_packs()
        ]
        print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


def _cmd_history(args: argparse.Namespace) -> int:
    cfg = get_settings()
    store = AuditStore(cfg.sqlite_path, cfg.migrations_dir)
    items = store.list_history(limit=args.limit, language=args.language, status=args.status)
    print(json.dumps([i.model_dump() for i in items], indent=2, ensure_ascii=False))
    return 0


def _cmd_trends(args: argparse.Namespace) -> int:
    cfg = get_settings()
    store = AuditStore(cfg.sqlite_path, cfg.migrations_dir)
    points = store.get_trends(days=args.days)
    print(json.dumps([p.model_dump() for p in points], indent=2, ensure_ascii=False))
    return 0


def _cmd_openapi(args: argparse.Namespace) -> int:
    from .api.app import create_app

    app = create_app()
    text = json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from .api.app import create_app

    uvicorn.run(create_app(), host=args.host, port=args.port, log_level=args.log_level.lower())
    return 0


def _build_legacy_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="rag-audit", description="Verify RAG answer claims against source documents.")
    ap.add_argument("--source", required=True, type=Path)
    ap.add_argument("--answer", required=True, type=Path)
    ap.add_argument("--threshold", type=float, default=0.45)
    ap.add_argument("--format", choices=("json", "md"), default="md")
    ap.add_argument("--min-grounded", type=float, default=0.0, help="Exit 2 if groundedness % falls below threshold")
    return ap


def _build_subcommand_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="rag-audit",
        description="Multilingual RAG citation verifier, Legal/Consumer Policy DSL, and SQLite audit platform.",
    )
    sub = ap.add_subparsers(dest="command", required=True)

    pa = sub.add_parser("audit", help="Run full multilingual grounding + policy audit.")
    pa.add_argument("--source", required=True, type=Path)
    pa.add_argument("--answer", required=True, type=Path)
    pa.add_argument("--policies", default="enterprise_ai_grounding")
    pa.add_argument("--language", choices=("en", "hi", "mr", "hinglish"))
    pa.add_argument("--threshold", type=float, default=0.45)
    pa.add_argument("--format", choices=("json", "md", "html"), default="md")
    pa.add_argument("--min-grounded", type=float, default=0.0)
    pa.add_argument("--doc-ref", default="")
    pa.add_argument("--persist", action="store_true")
    pa.add_argument("--fail-on-block", action="store_true")
    pa.set_defaults(func=_cmd_audit)

    pp = sub.add_parser("policies", help="List or inspect loaded YAML/JSON policy packs.")
    pp.add_argument("--pack-id")
    pp.set_defaults(func=_cmd_policies)

    ph = sub.add_parser("history", help="List persisted SQLite audit runs.")
    ph.add_argument("--limit", type=int, default=20)
    ph.add_argument("--language", choices=("en", "hi", "mr", "hinglish"))
    ph.add_argument("--status", choices=("PASS", "WARN", "BLOCK"))
    ph.set_defaults(func=_cmd_history)

    pt = sub.add_parser("trends", help="Show daily compliance trend aggregates from SQLite views.")
    pt.add_argument("--days", type=int, default=30)
    pt.set_defaults(func=_cmd_trends)

    po = sub.add_parser("openapi", help="Export OpenAPI 3.1 JSON specification.")
    po.add_argument("--output", type=Path)
    po.set_defaults(func=_cmd_openapi)

    ps = sub.add_parser("serve", help="Run the FastAPI HTTP server.")
    ps.add_argument("--host", default="0.0.0.0")
    ps.add_argument("--port", type=int, default=8003)
    ps.add_argument("--log-level", default="info")
    ps.set_defaults(func=_cmd_serve)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] in {"audit", "policies", "history", "trends", "openapi", "serve"}:
        args = _build_subcommand_parser().parse_args(args_list)
        handler = args.func
        return int(handler(args))

    # Legacy mode
    args = _build_legacy_parser().parse_args(args_list)
    rep = audit_document(args.source.read_text(encoding="utf-8"), args.answer.read_text(encoding="utf-8"), args.threshold)
    if args.format == "json":
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        s = rep["summary"]
        print(f"# RAG Audit ({s['grounded_pct']}% Grounded — {s['supported']}/{s['total_claims']} supported)\n")
        for c in rep["claims"]:
            print(f"- **[{c['verdict']}]** #{c['index']} (cos={c['cosine_similarity']:.2f}): {c['claim']} — {c['reason']}")
    return 2 if float(rep["summary"]["grounded_pct"]) < float(args.min_grounded) else 0


if __name__ == "__main__":
    raise SystemExit(main())
