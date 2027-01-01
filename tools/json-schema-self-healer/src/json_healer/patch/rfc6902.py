"""RFC 6902 JSON Patch generator, applier, and unified text diff utilities."""

from __future__ import annotations

import copy
import difflib
from typing import Any


def escape_pointer(segment: str) -> str:
    return segment.replace("~", "~0").replace("/", "~1")


def unescape_pointer(segment: str) -> str:
    return segment.replace("~1", "/").replace("~0", "~")


def generate_rfc6902_patch(source: Any, target: Any, prefix: str = "") -> list[dict[str, Any]]:
    """Compute minimal RFC 6902 patch operations transforming ``source`` into ``target``."""
    ops: list[dict[str, Any]] = []
    if type(source) is not type(target):
        ops.append({"op": "replace", "path": prefix or "", "value": copy.deepcopy(target)})
        return ops
    if isinstance(source, dict) and isinstance(target, dict):
        for key in source:
            if key not in target:
                ops.append({"op": "remove", "path": f"{prefix}/{escape_pointer(key)}"})
        for key, tval in target.items():
            ptr = f"{prefix}/{escape_pointer(key)}"
            if key not in source:
                ops.append({"op": "add", "path": ptr, "value": copy.deepcopy(tval)})
            elif source[key] != tval:
                ops.extend(generate_rfc6902_patch(source[key], tval, ptr))
        return ops
    if isinstance(source, list) and isinstance(target, list):
        shared = min(len(source), len(target))
        for i in range(shared):
            if source[i] != target[i]:
                ops.extend(generate_rfc6902_patch(source[i], target[i], f"{prefix}/{i}"))
        if len(target) > shared:
            for i in range(shared, len(target)):
                ops.append({"op": "add", "path": f"{prefix}/{i}", "value": copy.deepcopy(target[i])})
        elif len(source) > shared:
            for i in range(len(source) - 1, shared - 1, -1):
                ops.append({"op": "remove", "path": f"{prefix}/{i}"})
        return ops
    if source != target:
        ops.append({"op": "replace", "path": prefix or "", "value": copy.deepcopy(target)})
    return ops


def apply_rfc6902_patch(doc: Any, patch: list[dict[str, Any]]) -> Any:
    """Apply RFC 6902 add/remove/replace operations to a deep copy of ``doc``."""
    result = copy.deepcopy(doc)
    for op_item in patch:
        op = op_item["op"]
        ptr = str(op_item["path"])
        if ptr == "":
            if op in {"replace", "add"}:
                result = copy.deepcopy(op_item.get("value"))
            continue
        parts = [unescape_pointer(p) for p in ptr.lstrip("/").split("/")]
        parent = result
        for seg in parts[:-1]:
            parent = parent[int(seg)] if isinstance(parent, list) else parent[seg]
        last = parts[-1]
        if op == "add":
            if isinstance(parent, list):
                idx = len(parent) if last == "-" else int(last)
                parent.insert(idx, copy.deepcopy(op_item.get("value")))
            else:
                parent[last] = copy.deepcopy(op_item.get("value"))
        elif op == "replace":
            if isinstance(parent, list):
                parent[int(last)] = copy.deepcopy(op_item.get("value"))
            else:
                parent[last] = copy.deepcopy(op_item.get("value"))
        elif op == "remove":
            if isinstance(parent, list):
                parent.pop(int(last))
            else:
                parent.pop(last, None)
        else:
            raise ValueError(f"Unsupported RFC 6902 operation: {op!r}")
    return result


def unified_diff(original: str, repaired: str) -> str:
    return "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            repaired.splitlines(keepends=True),
            fromfile="raw_output.txt",
            tofile="repaired.json",
        )
    )
