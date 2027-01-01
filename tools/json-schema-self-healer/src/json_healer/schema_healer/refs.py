"""Local JSON Schema Draft 2020-12 $ref resolver with circular reference protection."""

from __future__ import annotations

from typing import Any

from ..exceptions import SchemaResolutionError


def resolve_ref(ref: str, root_schema: dict[str, Any]) -> dict[str, Any]:
    """Resolve local JSON Pointer references like ``#/$defs/ToolCall``."""
    if not ref.startswith("#"):
        raise SchemaResolutionError(f"External $ref URIs are disabled for safety: {ref!r}")
    if ref == "#":
        return root_schema
    parts = [p.replace("~1", "/").replace("~0", "~") for p in ref[2:].split("/") if p]
    node: Any = root_schema
    for seg in parts:
        if isinstance(node, dict) and seg in node:
            node = node[seg]
        else:
            raise SchemaResolutionError(f"Unresolvable JSON Schema $ref: {ref!r}")
    if not isinstance(node, dict):
        raise SchemaResolutionError(f"$ref target is not a schema object: {ref!r}")
    return node


def dereference(schema: dict[str, Any], root_schema: dict[str, Any], seen: frozenset[str] = frozenset()) -> dict[str, Any]:
    """Follow local $ref chains while guarding against circular definitions."""
    ref = schema.get("$ref")
    if not isinstance(ref, str):
        return schema
    if ref in seen:
        raise SchemaResolutionError(f"Circular $ref detected: {ref!r}")
    target = resolve_ref(ref, root_schema)
    merged = {**target, **{k: v for k, v in schema.items() if k != "$ref"}}
    if "$ref" in target:
        return dereference(merged, root_schema, seen | {ref})
    return merged
