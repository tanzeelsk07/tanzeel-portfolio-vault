from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional
from .repair import repair_text, unified_diff
from .validator import validate


def heal_payload(raw: str, schema: Optional[Dict[str, object]] = None) -> Dict[str, object]:
    repaired, repairs = repair_text(raw)
    try:
        parsed = json.loads(repaired)
    except json.JSONDecodeError as exc:
        return {"ok": False, "repairs": repairs, "parse_error": str(exc), "schema_errors": [], "repaired_text": repaired}
    pretty = json.dumps(parsed, indent=2, ensure_ascii=False)
    errs = validate(parsed, schema) if schema else []
    return {
        "ok": len(errs) == 0,
        "repairs": repairs,
        "parse_error": None,
        "schema_errors": errs,
        "parsed": parsed,
        "repaired_text": pretty,
        "diff": unified_diff(raw, pretty + "\n"),
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="json-heal", description="Repair malformed LLM JSON and validate against JSON Schema.")
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--schema", type=Path)
    ap.add_argument("--batch-jsonl", action="store_true", help="Treat --input as newline-delimited raw JSON payloads")
    ap.add_argument("--show-diff", action="store_true")
    args = ap.parse_args(argv)

    schema = json.loads(args.schema.read_text(encoding="utf-8")) if args.schema else None
    if args.batch_jsonl:
        lines = [ln for ln in args.input.read_text(encoding="utf-8").splitlines() if ln.strip()]
        results = [heal_payload(ln, schema) for ln in lines]
        print(json.dumps({"total": len(results), "valid": sum(1 for r in results if r["ok"]), "results": results}, indent=2))
        return 0 if all(r["ok"] for r in results) else 1

    res = heal_payload(args.input.read_text(encoding="utf-8"), schema)
    if args.show_diff and res.get("diff"):
        print(res["diff"])
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
