"""Command-line interface preserving legacy flags while exposing v3 subcommands."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .coding_eval import evaluate_coding_batch, get_preset_schema
from .compat import heal_and_validate
from .pipeline import heal_document
from .schema_healer import validate
from .schemas import (
    CodingEvalBatchRequest,
    CodingEvalSampleSchema,
    HealingPolicy,
)


def heal_payload(
    raw: str,
    schema: dict[str, Any] | None = None,
    *,
    policy: HealingPolicy | str = HealingPolicy.STRICT,
) -> dict[str, Any]:
    """Legacy-compatible helper delegating strictly to the unified pipeline."""
    return heal_and_validate(raw, schema, policy=policy)


def _load_schema(schema_path: Path | None, preset: str | None) -> dict[str, Any] | None:
    if schema_path is not None:
        loaded = json.loads(schema_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError(f"Schema at {schema_path} must be a JSON object.")
        return loaded
    if preset is not None:
        return get_preset_schema(preset)
    return None


def _cmd_heal(args: argparse.Namespace) -> int:
    schema = _load_schema(args.schema, args.preset)
    raw = sys.stdin.read() if str(args.input) == "-" else args.input.read_text(encoding="utf-8")
    res = heal_document(raw, schema, policy=args.policy, include_diff=True, include_patch=True)
    if args.show_diff and res.diff:
        print(res.diff)
    elif args.patch_only:
        print(json.dumps(res.patch, indent=2, ensure_ascii=False))
    else:
        print(res.model_dump_json(indent=2))
    return 0 if res.ok else 1


def _cmd_batch(args: argparse.Namespace) -> int:
    schema = _load_schema(args.schema, args.preset)
    lines = [ln for ln in args.input.read_text(encoding="utf-8").splitlines() if ln.strip()]
    results = [heal_payload(ln, schema, policy=args.policy) for ln in lines]
    summary = {
        "total": len(results),
        "valid": sum(1 for r in results if r["ok"]),
        "unrecoverable": sum(1 for r in results if r.get("status") == "unrecoverable"),
        "schema_invalid": sum(1 for r in results if r.get("status") == "schema_invalid"),
        "results": results,
    }
    output = json.dumps(summary, indent=2, ensure_ascii=False)
    if args.output is not None:
        args.output.write_text(output + "\n", encoding="utf-8")
    else:
        print(output)
    return 0 if all(bool(r["ok"]) for r in results) else 1


def _cmd_validate(args: argparse.Namespace) -> int:
    schema = _load_schema(args.schema, args.preset)
    if schema is None:
        print(json.dumps({"error": "Either --schema or --preset is required."}), file=sys.stderr)
        return 2
    data = json.loads(args.input.read_text(encoding="utf-8"))
    errors = validate(data, schema)
    print(json.dumps({"valid": not errors, "errors": errors}, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


def _cmd_eval(args: argparse.Namespace) -> int:
    raw_doc = json.loads(args.input.read_text(encoding="utf-8"))
    sample_list = raw_doc.get("samples", raw_doc) if isinstance(raw_doc, dict) else raw_doc
    samples = [CodingEvalSampleSchema.model_validate(item) for item in sample_list]
    k_values = [int(k) for k in args.k.split(",") if k.strip()]
    req = CodingEvalBatchRequest(samples=samples, k_values=k_values)
    report = evaluate_coding_batch(req)
    print(report.model_dump_json(indent=2))
    return 0


def _cmd_openapi(args: argparse.Namespace) -> int:
    from .api.app import create_app

    app = create_app()
    spec = app.openapi()
    text = json.dumps(spec, indent=2, ensure_ascii=False) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from .api.app import create_app

    app = create_app()
    uvicorn.run(app, host=args.host, port=args.port, log_level=args.log_level.lower())
    return 0


def _build_legacy_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="json-heal",
        description="Repair malformed LLM JSON and validate against Draft 2020-12 JSON Schema.",
    )
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--schema", type=Path)
    ap.add_argument("--preset", type=str)
    ap.add_argument("--policy", choices=["strict", "permissive"], default="strict")
    ap.add_argument("--batch-jsonl", action="store_true", help="Treat --input as newline-delimited raw JSON payloads")
    ap.add_argument("--show-diff", action="store_true")
    return ap


def _build_subcommand_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="json-heal",
        description="Deterministic LLM JSON lexer, Draft 2020-12 schema healer, RFC 6902 patcher, and coding-AI evaluator.",
    )
    sub = ap.add_subparsers(dest="command", required=True)

    p_heal = sub.add_parser("heal", help="Heal a single malformed JSON payload (or '-' for stdin).")
    p_heal.add_argument("input", type=Path)
    p_heal.add_argument("--schema", type=Path)
    p_heal.add_argument("--preset", type=str)
    p_heal.add_argument("--policy", choices=["strict", "permissive"], default="strict")
    p_heal.add_argument("--show-diff", action="store_true")
    p_heal.add_argument("--patch-only", action="store_true")
    p_heal.set_defaults(func=_cmd_heal)

    p_batch = sub.add_parser("batch", help="Heal newline-delimited raw payloads.")
    p_batch.add_argument("input", type=Path)
    p_batch.add_argument("--schema", type=Path)
    p_batch.add_argument("--preset", type=str)
    p_batch.add_argument("--policy", choices=["strict", "permissive"], default="strict")
    p_batch.add_argument("--output", type=Path)
    p_batch.set_defaults(func=_cmd_batch)

    p_val = sub.add_parser("validate", help="Validate already-valid JSON against a schema or preset.")
    p_val.add_argument("input", type=Path)
    p_val.add_argument("--schema", type=Path)
    p_val.add_argument("--preset", type=str)
    p_val.set_defaults(func=_cmd_validate)

    p_eval = sub.add_parser("eval", help="Score coding-AI tool-call candidates (pass@k & taxonomy breakdown).")
    p_eval.add_argument("input", type=Path)
    p_eval.add_argument("--k", default="1,3", help="Comma-separated k values for pass@k.")
    p_eval.set_defaults(func=_cmd_eval)

    p_oa = sub.add_parser("openapi", help="Export OpenAPI 3.1 JSON specification.")
    p_oa.add_argument("--output", type=Path)
    p_oa.set_defaults(func=_cmd_openapi)

    p_srv = sub.add_parser("serve", help="Run the FastAPI HTTP server.")
    p_srv.add_argument("--host", default="0.0.0.0")
    p_srv.add_argument("--port", type=int, default=8002)
    p_srv.add_argument("--log-level", default="info")
    p_srv.set_defaults(func=_cmd_serve)

    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    known_cmds = {"heal", "batch", "validate", "eval", "openapi", "serve"}
    if args_list and args_list[0] in known_cmds:
        args = _build_subcommand_parser().parse_args(args_list)
        handler = args.func
        return int(handler(args))

    # Legacy mode: --input ... [--schema ...] [--batch-jsonl] [--show-diff]
    args = _build_legacy_parser().parse_args(args_list)
    schema = _load_schema(args.schema, args.preset)
    if args.batch_jsonl:
        lines = [ln for ln in args.input.read_text(encoding="utf-8").splitlines() if ln.strip()]
        results = [heal_payload(ln, schema, policy=args.policy) for ln in lines]
        print(
            json.dumps(
                {
                    "total": len(results),
                    "valid": sum(1 for r in results if r["ok"]),
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0 if all(bool(r["ok"]) for r in results) else 1

    res = heal_payload(args.input.read_text(encoding="utf-8"), schema, policy=args.policy)
    if args.show_diff and res.get("diff"):
        print(res["diff"])
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if bool(res["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
