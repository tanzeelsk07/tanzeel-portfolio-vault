from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import List, Optional
from .engine import audit_document


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="rag-audit", description="Verify RAG answer claims against source documents.")
    ap.add_argument("--source", required=True, type=Path)
    ap.add_argument("--answer", required=True, type=Path)
    ap.add_argument("--threshold", type=float, default=0.45)
    ap.add_argument("--format", choices=("json", "md"), default="md")
    ap.add_argument("--min-grounded", type=float, default=0.0, help="Exit 2 if groundedness % falls below threshold")
    args = ap.parse_args(argv)
    rep = audit_document(args.source.read_text(encoding="utf-8"), args.answer.read_text(encoding="utf-8"), args.threshold)
    if args.format == "json":
        print(json.dumps(rep, indent=2))
    else:
        s = rep["summary"]
        print(f"# RAG Audit ({s['grounded_pct']}% Grounded — {s['supported']}/{s['total_claims']} supported)\n")
        for c in rep["claims"]:
            print(f"- **[{c['verdict']}]** #{c['index']} (cos={c['cosine_similarity']:.2f}): {c['claim']} — {c['reason']}")
    return 2 if rep["summary"]["grounded_pct"] < args.min_grounded else 0


if __name__ == "__main__":
    raise SystemExit(main())
