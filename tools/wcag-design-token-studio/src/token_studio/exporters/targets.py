"""Multi-target exporters: CSS light-dark(), SCSS, Tailwind, W3C DTCG, Figma, Unreal Slate/UMG, Android XML."""

from __future__ import annotations

import json
from typing import Any

from ..color_science.conversions import hex_to_srgb_unit, srgb_to_linear
from ..exceptions import ExportFormatError
from ..schemas import ExportFormat
from .dtcg import flatten_dtcg_tokens


def _normalize_flat(tokens: dict[str, Any]) -> dict[str, str]:
    if not tokens:
        return {}
    if all(isinstance(v, str) and not v.startswith("{") for v in tokens.values()):
        return {k.replace(".", "-"): str(v) for k, v in tokens.items()}
    return flatten_dtcg_tokens(tokens)


def export_tokens(
    tokens: dict[str, Any],
    fmt: ExportFormat | str,
    *,
    dark_tokens: dict[str, Any] | None = None,
) -> str:
    """Export design tokens to production CSS, Tailwind, Figma, Unreal Engine Slate/UMG, SCSS, W3C, or Android XML."""
    target = fmt.value.lower() if isinstance(fmt, ExportFormat) else fmt.strip().lower()
    flat = _normalize_flat(tokens)

    if target == "css":
        if dark_tokens:
            dark_flat = _normalize_flat(dark_tokens)
            lines = [":root {", "  color-scheme: light dark;"]
            for k, v in flat.items():
                dv = dark_flat.get(k, v)
                lines.append(f"  --color-{k}: light-dark({v}, {dv});")
            lines.append("}")
            return "\n".join(lines) + "\n"
        return ":root {\n" + "\n".join(f"  --color-{k}: {v};" for k, v in flat.items()) + "\n}\n"

    if target == "scss":
        return "\n".join(f"$color-{k}: {v};" for k, v in flat.items()) + "\n"

    if target == "tailwind":
        return "@theme {\n" + "\n".join(f"  --color-{k}: {v};" for k, v in flat.items()) + "\n}\n"

    if target == "tailwind_json":
        payload = {"theme": {"extend": {"colors": flat}}}
        return json.dumps(payload, indent=2) + "\n"

    if target == "android_xml":
        return "<resources>\n" + "\n".join(f'  <color name="{k.replace("-", "_")}">{v}</color>' for k, v in flat.items()) + "\n</resources>\n"

    if target == "w3c":
        return json.dumps({k: {"$value": v, "$type": "color"} for k, v in flat.items()}, indent=2) + "\n"

    if target == "figma":
        collection = {
            "collection": "DesignTokens",
            "modes": ["default"] + (["dark"] if dark_tokens else []),
            "variables": [
                {
                    "name": k.replace("-", "/"),
                    "type": "COLOR",
                    "valuesByMode": (
                        {"default": v, "dark": _normalize_flat(dark_tokens).get(k, v)}
                        if dark_tokens
                        else {"default": v}
                    ),
                }
                for k, v in flat.items()
            ],
        }
        return json.dumps(collection, indent=2) + "\n"

    if target == "unreal_json":
        ue_rows = {}
        for k, hex_val in flat.items():
            sr, sg, sb = hex_to_srgb_unit(hex_val)
            ue_rows[k.replace("-", "_")] = {
                "Hex": hex_val.upper(),
                "LinearColor": {
                    "R": round(srgb_to_linear(sr), 6),
                    "G": round(srgb_to_linear(sg), 6),
                    "B": round(srgb_to_linear(sb), 6),
                    "A": 1.0,
                },
            }
        return json.dumps({"SlateColorPalette": ue_rows}, indent=2) + "\n"

    if target == "unreal_ini":
        lines = ["[/Script/SlateCore.DesignTokenTheme]"]
        for k, hex_val in flat.items():
            sr, sg, sb = hex_to_srgb_unit(hex_val)
            name = k.replace("-", "_")
            lines.append(
                f"+Palette=(Name=\"{name}\",Color=(R={srgb_to_linear(sr):.6f},G={srgb_to_linear(sg):.6f},B={srgb_to_linear(sb):.6f},A=1.000000))"
            )
        return "\n".join(lines) + "\n"

    raise ExportFormatError(f"Unsupported export format {fmt!r}.")
