#!/usr/bin/env python3
"""
json-schema-self-healer — Zero-dependency Python CLI to repair malformed LLM JSON
and validate it against a JSON Schema subset (type, required, enum, min/max, pattern, nested).

Usage:
  python3 healer.py --input broken.txt --schema schema.json --format json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def repair_json_text(raw: str) -> Tuple[str, List[str]]:
    repairs: List[str] = []
    s = raw.strip()

    # 1. Strip markdown code fences (closed or unclosed opening fence)
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", s, re.I)
    if fence:
        s = fence.group(1).strip()
        repairs.append("Stripped markdown code fence")
    elif re.match(r"^```(?:json)?\s*", s, re.I):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.I)
        s = re.sub(r"```\s*$", "", s).strip()
        repairs.append("Stripped unclosed markdown code fence")

    # 2. Replace smart quotes with ASCII double quotes
    if any(ch in s for ch in ("“", "”", "‘", "’")):
        s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
        repairs.append("Normalized typographic smart quotes")

    # 3. Strip single-line // and block /* */ comments (outside strings)
    cleaned = re.sub(r"(?m)^\s*//.*$", "", s)
    cleaned = re.sub(r"/\*[\s\S]*?\*/", "", cleaned)
    if cleaned != s:
        s = cleaned
        repairs.append("Removed JS/C comments")

    # 4. Replace Python literals outside quotes
    for pat, rep, label in (
        (r"\bTrue\b", "true", "Converted Python True -> true"),
        (r"\bFalse\b", "false", "Converted Python False -> false"),
        (r"\bNone\b", "null", "Converted Python None -> null"),
    ):
        ns = re.sub(pat, rep, s)
        if ns != s:
            s = ns
            repairs.append(label)

    # 5. Convert single-quoted keys/strings to double quotes when needed
    if "'" in s:
        ns = re.sub(r"'([^'\\]*(?:\\.[^'\\]*)*)'", lambda m: json.dumps(m.group(1)), s)
        if ns != s:
            s = ns
            repairs.append("Converted single-quoted strings to double quotes")

    # 6. Quote bare object keys: { key: val } -> { "key": val }
    ns = re.sub(r'([{\s,])([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', s)
    if ns != s:
        s = ns
        repairs.append("Quoted unquoted object keys")

    # 7. Balance unclosed braces/brackets BEFORE trailing-comma cleanup
    open_curly = s.count("{") - s.count("}")
    open_sq = s.count("[") - s.count("]")
    if open_sq > 0:
        s += "]" * open_sq
        repairs.append(f"Closed {open_sq} missing ']' bracket(s)")
    if open_curly > 0:
        s += "}" * open_curly
        repairs.append(f"Closed {open_curly} missing '}}' brace(s)")

    # 8. Strip trailing commas before } or ]
    ns = re.sub(r",\s*([}\]])", r"\1", s)
    if ns != s:
        s = ns
        repairs.append("Removed trailing commas")

    return s, repairs


def _matches_type(val: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(val, dict)
    if expected == "array":
        return isinstance(val, list)
    if expected == "string":
        return isinstance(val, str)
    if expected == "boolean":
        return isinstance(val, bool)
    if expected == "integer":
        return isinstance(val, int) and not isinstance(val, bool)
    if expected == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    if expected == "null":
        return val is None
    return True


def validate_schema(data: Any, schema: Dict[str, Any], path: str = "$") -> List[str]:
    errors: List[str] = []
    expected_type = schema.get("type")
    if expected_type and not _matches_type(data, expected_type):
        errors.append(f"{path}: expected type '{expected_type}', got '{type(data).__name__}'")
        return errors

    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: value {data!r} not in enum {schema['enum']}")

    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{path}: {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{path}: {data} > maximum {schema['maximum']}")

    if isinstance(data, str) and "pattern" in schema:
        if not re.search(schema["pattern"], data):
            errors.append(f"{path}: string {data!r} does not match pattern {schema['pattern']!r}")

    if isinstance(data, dict):
        for req in schema.get("required", []):
            if req not in data:
                errors.append(f"{path}: missing required key '{req}'")
        for k, sub in schema.get("properties", {}).items():
            if k in data:
                errors.extend(validate_schema(data[k], sub, f"{path}.{k}"))

    if isinstance(data, list) and "items" in schema:
        for i, item in enumerate(data):
            errors.extend(validate_schema(item, schema["items"], f"{path}[{i}]"))

    return errors


def heal_and_validate(raw: str, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    repaired, repairs = repair_json_text(raw)
    try:
        parsed = json.loads(repaired)
    except json.JSONDecodeError as exc:
        return {"ok": False, "repairs": repairs, "repaired_text": repaired, "parse_error": str(exc), "schema_errors": []}
    errors = validate_schema(parsed, schema) if schema else []
    return {
        "ok": len(errors) == 0,
        "repairs": repairs,
        "repaired_text": json.dumps(parsed, indent=2, ensure_ascii=False),
        "parsed": parsed,
        "parse_error": None,
        "schema_errors": errors,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Repair broken LLM JSON and validate against JSON Schema.")
    ap.add_argument("--input", required=True, type=Path, help="Path to raw/malformed JSON text file")
    ap.add_argument("--schema", type=Path, help="Optional JSON Schema file")
    ap.add_argument("--out", type=Path, help="Optional path to write repaired JSON")
    args = ap.parse_args(argv)

    raw = args.input.read_text(encoding="utf-8")
    schema = json.loads(args.schema.read_text(encoding="utf-8")) if args.schema else None
    result = heal_and_validate(raw, schema)
    if args.out and result["parse_error"] is None:
        args.out.write_text(result["repaired_text"] + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
