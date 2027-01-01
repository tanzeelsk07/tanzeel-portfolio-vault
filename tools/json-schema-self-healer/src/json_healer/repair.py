from __future__ import annotations
import difflib
import json
import re
from typing import List, Tuple


def repair_text(raw: str) -> Tuple[str, List[str]]:
    repairs: List[str] = []
    s = raw.strip()

    closed = re.search(r"```(?:json)?\s*([\s\S]*?)```", s, re.I)
    if closed:
        s = closed.group(1).strip()
        repairs.append("Stripped markdown code fence")
    elif re.match(r"^```(?:json)?\s*", s, re.I):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.I)
        s = re.sub(r"```\s*$", "", s).strip()
        repairs.append("Stripped unclosed markdown code fence")

    if any(ch in s for ch in ("“", "”", "‘", "’")):
        s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
        repairs.append("Normalized typographic smart quotes")

    cleaned = re.sub(r"(?m)^\s*//.*$", "", s)
    cleaned = re.sub(r"/\*[\s\S]*?\*/", "", cleaned)
    if cleaned != s:
        s = cleaned
        repairs.append("Removed JS/C comments")

    for pat, rep, label in (
        (r"\bTrue\b", "true", "Converted Python True -> true"),
        (r"\bFalse\b", "false", "Converted Python False -> false"),
        (r"\bNone\b", "null", "Converted Python None -> null"),
        (r"\bNaN\b", "null", "Converted NaN -> null"),
    ):
        ns = re.sub(pat, rep, s)
        if ns != s:
            s = ns
            repairs.append(label)

    if "'" in s:
        ns = re.sub(r"'([^'\\]*(?:\\.[^'\\]*)*)'", lambda m: json.dumps(m.group(1)), s)
        if ns != s:
            s = ns
            repairs.append("Converted single quotes to double quotes")

    ns = re.sub(r'([{\s,])([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', s)
    if ns != s:
        s = ns
        repairs.append("Quoted bare object keys")

    open_sq = s.count("[") - s.count("]")
    if open_sq > 0:
        s += "]" * open_sq
        repairs.append(f"Closed {open_sq} missing ']' bracket(s)")
    open_cu = s.count("{") - s.count("}")
    if open_cu > 0:
        s += "}" * open_cu
        repairs.append(f"Closed {open_cu} missing '}}' brace(s)")

    ns = re.sub(r",\s*([}\]])", r"\1", s)
    if ns != s:
        s = ns
        repairs.append("Removed trailing commas")
    return s, repairs


def unified_diff(original: str, repaired: str) -> str:
    return "".join(difflib.unified_diff(
        original.splitlines(keepends=True),
        repaired.splitlines(keepends=True),
        fromfile="raw_output.txt",
        tofile="repaired.json",
    ))
