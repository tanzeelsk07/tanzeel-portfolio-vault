"""W3C Design Tokens Community Group (DTCG) JSON parser with alias resolution and cycle detection."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..exceptions import DtcgParseError, PresetNotFoundError

_ALIAS_RE = re.compile(r"^\{([A-Za-z0-9_.\-]+)\}$")


def _extract_raw_map(node: dict[str, Any], prefix: str, out: dict[str, str]) -> None:
    if "$value" in node:
        val = node["$value"]
        if not isinstance(val, str):
            raise DtcgParseError(f"Token {prefix!r} must have string $value, got {type(val).__name__}.")
        out[prefix] = val
        return
    for key, child in node.items():
        if key.startswith("$"):
            continue
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(child, dict):
            _extract_raw_map(child, path, out)
        elif isinstance(child, str):
            # Support flat {token_name: "#rrggbb"} dictionaries cleanly
            out[path] = child
        else:
            raise DtcgParseError(f"Invalid node type at {path!r}: {type(child).__name__}.")


def parse_dtcg(doc: dict[str, Any]) -> dict[str, str]:
    """Parse flat or nested W3C DTCG JSON and resolve ``{alias.path}`` references with cycle guard."""
    if not isinstance(doc, dict):
        raise DtcgParseError("DTCG document must be a JSON object.")
    raw: dict[str, str] = {}
    _extract_raw_map(doc, "", raw)

    resolved: dict[str, str] = {}

    def _resolve(name: str, seen: frozenset[str]) -> str:
        if name in resolved:
            return resolved[name]
        if name not in raw:
            raise DtcgParseError(f"Unresolved DTCG token alias: {{{name}}}")
        val = raw[name].strip()
        m = _ALIAS_RE.match(val)
        if m:
            target = m.group(1)
            if target in seen:
                raise DtcgParseError(f"Circular DTCG token alias detected: {name} -> {target}")
            final = _resolve(target, seen | {name})
            resolved[name] = final
            return final
        resolved[name] = val
        return val

    for key in raw:
        _resolve(key, frozenset())
    return resolved


def flatten_dtcg_tokens(doc: dict[str, Any]) -> dict[str, str]:
    """Flatten DTCG token names into CSS-safe hyphenated keys (e.g., ``surface-abyss``)."""
    parsed = parse_dtcg(doc)
    return {k.replace(".", "-"): v for k, v in parsed.items()}


def load_preset_tokens(presets_dir: Path, preset_id: str | None = None) -> dict[str, dict[str, Any]]:
    if not presets_dir.is_dir():
        return {}
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(presets_dir.glob("*.tokens.json")):
        key = path.name.replace(".tokens.json", "")
        found[key] = json.loads(path.read_text(encoding="utf-8"))
    if preset_id is not None:
        if preset_id not in found:
            raise PresetNotFoundError(
                f"Unknown preset {preset_id!r}. Available: {', '.join(sorted(found)) or '(none)'}"
            )
        return {preset_id: found[preset_id]}
    return found
