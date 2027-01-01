"""Command-line interface for wcag-design-token-studio (v3 subcommands + legacy wrapper modes)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .color_science import audit_cvd_palette, audit_palette_full, remediate_oklch, simulate_cvd
from .engine import audit_palette
from .exporters import export_tokens, flatten_dtcg_tokens
from .schemas import ExportFormat, UxAuditRequest
from .validators import audit_ux_components


def _load_flat_tokens(path: Path) -> dict[str, str]:
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    if all(isinstance(v, str) and not v.startswith("{") for v in raw.values()):
        return {str(k): str(v) for k, v in raw.items()}
    return flatten_dtcg_tokens(raw)


def main_legacy(argv: list[str] | None = None) -> int:
    """Backward-compatible CLI invoked by root ``wcag_audit.py``."""
    ap = argparse.ArgumentParser(
        prog="wcag_audit.py",
        description="Audit WCAG 2.1 contrast ratios across a JSON design-token palette.",
    )
    ap.add_argument("--tokens", required=True, type=Path, help="Path to JSON token file.")
    ap.add_argument("--min", dest="min_ratio", type=float, default=4.5, help="Minimum WCAG ratio.")
    ap.add_argument("--format", dest="fmt", choices=("json", "summary"), default="json")
    args = ap.parse_args(argv)

    tokens = _load_flat_tokens(args.tokens)
    report = audit_palette(tokens, min_ratio=args.min_ratio)
    if args.fmt == "summary":
        print(
            f"pairs={report['total_pairs']} passing={report['passing_pairs']} "
            f"aaa={report['aaa_pairs']} apca_readable={report['apca_readable_pairs']}"
        )
    else:
        print(json.dumps(report, indent=2))
    return 0


def _build_v3_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="token-studio",
        description="WCAG 2.1, APCA Lc, OKLCH remediation, CVD simulation, UX validators, and W3C DTCG exporters.",
    )
    sub = ap.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Audit palette contrast (WCAG 2.1 + APCA Lc).")
    p_audit.add_argument("--tokens", required=True, type=Path)
    p_audit.add_argument("--min", dest="min_ratio", type=float, default=4.5)

    p_rem = sub.add_parser("remediate", help="Auto-remediate foreground color in OKLCH space.")
    p_rem.add_argument("fg", help="Foreground hex color.")
    p_rem.add_argument("bg", help="Background hex color.")
    p_rem.add_argument("--wcag", type=float, default=4.5)
    p_rem.add_argument("--apca", type=float, default=None)
    p_rem.add_argument("--lock-chroma", action="store_true")

    p_cvd = sub.add_parser("cvd", help="Run pairwise CVD distinguishability audit.")
    p_cvd.add_argument("--tokens", required=True, type=Path)
    p_cvd.add_argument("--min-delta-e", type=float, default=0.08)

    p_exp = sub.add_parser("export", help="Parse W3C DTCG tokens and export to target format.")
    p_exp.add_argument("--tokens", required=True, type=Path)
    p_exp.add_argument("--dark-tokens", type=Path, default=None)
    p_exp.add_argument("--format", choices=[f.value for f in ExportFormat], default="css")

    p_ux = sub.add_parser("ux-check", help="Validate focus rings, tab order, touch targets, typography, and motion.")
    p_ux.add_argument("--spec", required=True, type=Path)

    p_spec = sub.add_parser("openapi", help="Print OpenAPI 3.1 schema JSON.")
    p_spec.add_argument("--out", type=Path, default=None)

    p_srv = sub.add_parser("serve", help="Run FastAPI server.")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8004)
    return ap


def _main_legacy_flags(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        prog="token-studio",
        description="Audit, auto-fix, simulate CVD, and export color design tokens.",
    )
    ap.add_argument("--tokens", required=True, type=Path)
    ap.add_argument(
        "--export",
        choices=("css", "scss", "tailwind", "tailwind_json", "w3c", "figma", "unreal_json", "unreal_ini", "android_xml"),
    )
    ap.add_argument("--fix-fg", nargs=2, metavar=("FG", "BG"))
    ap.add_argument("--cvd", choices=("deuteranopia", "protanopia", "tritanopia", "achromatopsia"))
    args = ap.parse_args(argv)

    tokens = _load_flat_tokens(args.tokens)
    if args.fix_fg:
        fg, bg = args.fix_fg
        print(remediate_oklch(fg, bg, target_wcag=4.5).fg_after)
        return 0
    if args.cvd:
        tokens = {k: simulate_cvd(v, args.cvd) for k, v in tokens.items()}
    if args.export:
        print(export_tokens(tokens, args.export), end="")
        return 0
    rep = audit_palette_full(tokens)
    print(json.dumps({f"{p.fg}/{p.bg}": p.wcag_ratio for p in rep.pairs}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    v3_cmds = {"audit", "remediate", "cvd", "export", "ux-check", "openapi", "serve"}
    if not args_list or (args_list[0].startswith("-") and args_list[0] not in ("-h", "--help")):
        if not args_list:
            _build_v3_parser().print_help()
            return 0
        return _main_legacy_flags(args_list)
    if args_list[0] not in v3_cmds and args_list[0] not in ("-h", "--help"):
        return _main_legacy_flags(args_list)

    args = _build_v3_parser().parse_args(args_list)
    if args.command == "audit":
        tokens = _load_flat_tokens(args.tokens)
        print(audit_palette_full(tokens, min_ratio=args.min_ratio).model_dump_json(indent=2))
        return 0
    if args.command == "remediate":
        res = remediate_oklch(
            args.fg,
            args.bg,
            target_wcag=args.wcag,
            target_apca=args.apca,
            lock_chroma=args.lock_chroma,
        )
        print(res.model_dump_json(indent=2))
        return 0
    if args.command == "cvd":
        tokens = _load_flat_tokens(args.tokens)
        print(audit_cvd_palette(tokens, min_delta_e=args.min_delta_e).model_dump_json(indent=2))
        return 0
    if args.command == "export":
        doc: dict[str, Any] = json.loads(args.tokens.read_text(encoding="utf-8"))
        dark_doc = json.loads(args.dark_tokens.read_text(encoding="utf-8")) if args.dark_tokens else None
        print(export_tokens(doc, args.format, dark_tokens=dark_doc), end="")
        return 0
    if args.command == "ux-check":
        payload = json.loads(args.spec.read_text(encoding="utf-8"))
        print(audit_ux_components(UxAuditRequest.model_validate(payload)).model_dump_json(indent=2))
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
