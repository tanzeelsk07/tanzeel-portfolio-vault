#!/usr/bin/env python3
"""Build deterministic lightweight (< 1 MB total) sample fixtures under data/ for CI and UI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from token_studio.generator import (  # noqa: E402
    generate_cvd_palette_cases,
    generate_remediation_cases,
    generate_ux_audit_cases,
)


def _dtcg_alias_fixtures() -> dict[str, object]:
    return {
        "$schema": "https://tr.designtokens.org/format/",
        "$description": "Multi-brand W3C DTCG alias resolution and theme override regression corpus.",
        "themes": {
            "obsidian_forge_hud": {
                "primitive": {
                    "obsidian": {
                        "950": {"$value": "#06090e", "$type": "color"},
                        "900": {"$value": "#0c131d", "$type": "color"},
                        "800": {"$value": "#16202e", "$type": "color"},
                    },
                    "ivory": {
                        "100": {"$value": "#f6f1e7", "$type": "color"},
                        "300": {"$value": "#c8c2b7", "$type": "color"},
                    },
                    "brass": {
                        "400": {"$value": "#e8b86d", "$type": "color"},
                        "500": {"$value": "#d09c48", "$type": "color"},
                    },
                    "ember": {"500": {"$value": "#ff6b35", "$type": "color"}},
                    "cyan": {"400": {"$value": "#5ce1e6", "$type": "color"}},
                },
                "semantic": {
                    "bg": {
                        "canvas": {"$value": "{primitive.obsidian.950}", "$type": "color"},
                        "panel": {"$value": "{primitive.obsidian.900}", "$type": "color"},
                        "elevated": {"$value": "{primitive.obsidian.800}", "$type": "color"},
                    },
                    "fg": {
                        "primary": {"$value": "{primitive.ivory.100}", "$type": "color"},
                        "muted": {"$value": "{primitive.ivory.300}", "$type": "color"},
                    },
                    "accent": {
                        "brass": {"$value": "{primitive.brass.400}", "$type": "color"},
                        "hazard": {"$value": "{primitive.ember.500}", "$type": "color"},
                        "focus": {"$value": "{primitive.cyan.400}", "$type": "color"},
                    },
                },
            },
            "editorial_light": {
                "primitive": {
                    "paper": {
                        "0": {"$value": "#ffffff", "$type": "color"},
                        "50": {"$value": "#f6f3ee", "$type": "color"},
                        "200": {"$value": "#dfd9ce", "$type": "color"},
                    },
                    "ink": {
                        "900": {"$value": "#151a22", "$type": "color"},
                        "600": {"$value": "#4b5563", "$type": "color"},
                    },
                    "cobalt": {"700": {"$value": "#0b57d0", "$type": "color"}},
                    "crimson": {"700": {"$value": "#b42318", "$type": "color"}},
                    "teal": {"700": {"$value": "#0e7490", "$type": "color"}},
                },
                "semantic": {
                    "bg": {
                        "canvas": {"$value": "{primitive.paper.50}", "$type": "color"},
                        "panel": {"$value": "{primitive.paper.0}", "$type": "color"},
                        "elevated": {"$value": "{primitive.paper.200}", "$type": "color"},
                    },
                    "fg": {
                        "primary": {"$value": "{primitive.ink.900}", "$type": "color"},
                        "muted": {"$value": "{primitive.ink.600}", "$type": "color"},
                    },
                    "accent": {
                        "primary": {"$value": "{primitive.cobalt.700}", "$type": "color"},
                        "danger": {"$value": "{primitive.crimson.700}", "$type": "color"},
                        "info": {"$value": "{primitive.teal.700}", "$type": "color"},
                    },
                },
            },
            "refund_status_states": {
                "state": {
                    "pending": {"$value": "#e8b86d", "$type": "color"},
                    "processing": {"$value": "#5ce1e6", "$type": "color"},
                    "settled": {"$value": "#4ade80", "$type": "color"},
                    "failed": {"$value": "#ff6b6b", "$type": "color"},
                    "surface": {"$value": "#0c131d", "$type": "color"},
                }
            },
        },
        "expected_invalid_cases": [
            {"id": "missing_ref", "doc": {"a": {"$value": "{missing.token}", "$type": "color"}}},
            {
                "id": "two_node_cycle",
                "doc": {
                    "a": {"$value": "{b}", "$type": "color"},
                    "b": {"$value": "{a}", "$type": "color"},
                },
            },
            {
                "id": "non_string_value",
                "doc": {"bad": {"$value": 123, "$type": "color"}},
            },
        ],
    }


def main() -> int:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    remediation_cases = generate_remediation_cases(1800, seed=202705)
    cvd_cases = generate_cvd_palette_cases(420, seed=202706)
    ux_cases = generate_ux_audit_cases(360, seed=202707)
    dtcg_cases = _dtcg_alias_fixtures()

    files = {
        "theme_remediation_benchmark.json": remediation_cases,
        "cvd_palette_suite.json": cvd_cases,
        "ux_component_audit_fixtures.json": ux_cases,
        "dtcg_multi_brand_aliases.json": dtcg_cases,
    }
    total_bytes = 0
    for name, payload in files.items():
        raw = json.dumps(payload, indent=2) + "\n"
        out = data_dir / name
        out.write_text(raw, encoding="utf-8")
        sz = out.stat().st_size
        total_bytes += sz
        print(f"wrote {out.relative_to(ROOT)} ({sz / 1024:.1f} KiB)")

    print(f"total data/ size: {total_bytes / 1024:.1f} KiB ({total_bytes / (1024 * 1024):.3f} MiB)")
    if total_bytes >= 1024 * 1024:
        raise RuntimeError(f"data/ exceeded 1 MiB budget: {total_bytes} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
