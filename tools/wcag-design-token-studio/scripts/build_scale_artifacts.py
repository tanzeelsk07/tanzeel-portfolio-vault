#!/usr/bin/env python3
"""Deterministic multi-tier scale artifact builder writing into gitignored artifacts/."""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from token_studio.color_science import apca_contrast, contrast_ratio, oklch_to_hex  # noqa: E402

PROFILES: dict[str, dict[str, Any]] = {
    "smoke": {
        "rows": 200_000,
        "approx_jsonl_bytes_per_row": 318,
        "approx_parquet_bytes_per_row": 12,
        "description": "Fast end-to-end verification (~60-65 MB JSONL + Parquet).",
    },
    "standard": {
        "rows": 1_250_000,
        "approx_jsonl_bytes_per_row": 318,
        "approx_parquet_bytes_per_row": 12,
        "description": "Standard multi-brand matrix corpus (~390-410 MB).",
    },
    "enterprise": {
        "rows": 2_400_000,
        "approx_jsonl_bytes_per_row": 318,
        "approx_parquet_bytes_per_row": 12,
        "description": "Enterprise 2.4M theme token matrix + remediation dataset (~750-780 MB).",
    },
}

_BRANDS = (
    "obsidian_hud",
    "editorial_light",
    "fintech_ledger",
    "commerce_web",
    "mobile_companion",
    "telemetry_deck",
)
_BGS = ("#06090e", "#0c131d", "#16202e", "#f6f3ee", "#ffffff", "#6c737f")
_MODES = ("default", "dark", "high_contrast", "deuteranopia_safe")


def _plan(profile_name: str) -> dict[str, Any]:
    cfg = PROFILES[profile_name]
    rows = int(cfg["rows"])
    est_jsonl = rows * int(cfg["approx_jsonl_bytes_per_row"])
    est_parquet = rows * int(cfg["approx_parquet_bytes_per_row"])
    return {
        "profile": profile_name,
        "description": cfg["description"],
        "rows": rows,
        "estimated_jsonl_mb": round(est_jsonl / (1024 * 1024), 2),
        "estimated_parquet_mb": round(est_parquet / (1024 * 1024), 2),
        "estimated_total_mb": round((est_jsonl + est_parquet) / (1024 * 1024), 2),
        "output_dir": str(ROOT / "artifacts" / profile_name),
    }


def _generate(profile_name: str, *, seed: int = 202705) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    cfg = PROFILES[profile_name]
    rows = int(cfg["rows"])
    out_dir = ROOT / "artifacts" / profile_name
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "token_matrices.jsonl"
    parquet_path = out_dir / "token_matrices.parquet"

    # Precompute a compact pool of realistic OKLCH colors to achieve high generation throughput.
    rng = random.Random(seed)
    fg_pool = [
        oklch_to_hex(rng.uniform(0.22, 0.92), rng.uniform(0.02, 0.22), rng.uniform(0.0, 359.9))
        for _ in range(2048)
    ]
    pair_cache: dict[tuple[str, str], tuple[float, float]] = {}
    for fg in fg_pool:
        for bg in _BGS:
            pair_cache[(fg, bg)] = (contrast_ratio(fg, bg), apca_contrast(fg, bg))

    cols: dict[str, list[Any]] = {
        "row_id": [],
        "brand": [],
        "mode": [],
        "fg_hex": [],
        "bg_hex": [],
        "wcag_ratio": [],
        "apca_lc": [],
        "aa_pass": [],
        "aaa_pass": [],
        "target_wcag": [],
        "note": [],
    }
    chunk_size = 20_000
    writer: pq.ParquetWriter | None = None

    with jsonl_path.open("w", encoding="utf-8") as fh:
        for i in range(rows):
            brand = _BRANDS[i % len(_BRANDS)]
            mode = _MODES[i % len(_MODES)]
            fg = fg_pool[(i * 7 + (i >> 4)) % len(fg_pool)]
            bg = _BGS[(i * 3) % len(_BGS)]
            wcag_r, apca_lc = pair_cache[(fg, bg)]
            aa = wcag_r >= 4.5
            aaa = wcag_r >= 7.0
            target = 7.0 if mode == "high_contrast" else 4.5
            note = (
                "compliant_high_contrast_pair"
                if aaa
                else ("aa_body_pass_needs_aaa_boost" if aa else "below_aa_oklch_remediation_candidate")
            )
            rec = {
                "row_id": f"tm-{i + 1:07d}",
                "brand": brand,
                "mode": mode,
                "token_path": f"{brand}.semantic.fg.slot_{i % 64:02d}",
                "fg_hex": fg,
                "bg_hex": bg,
                "wcag_ratio": wcag_r,
                "apca_lc": apca_lc,
                "aa_pass": aa,
                "aaa_pass": aaa,
                "target_wcag": target,
                "remediation_note": note,
            }
            fh.write(json.dumps(rec) + "\n")

            cols["row_id"].append(rec["row_id"])
            cols["brand"].append(brand)
            cols["mode"].append(mode)
            cols["fg_hex"].append(fg)
            cols["bg_hex"].append(bg)
            cols["wcag_ratio"].append(wcag_r)
            cols["apca_lc"].append(apca_lc)
            cols["aa_pass"].append(aa)
            cols["aaa_pass"].append(aaa)
            cols["target_wcag"].append(target)
            cols["note"].append(note)

            if len(cols["row_id"]) >= chunk_size:
                tbl = pa.table(cols)
                if writer is None:
                    writer = pq.ParquetWriter(str(parquet_path), tbl.schema, compression="snappy")
                writer.write_table(tbl)
                for lst in cols.values():
                    lst.clear()

        if cols["row_id"]:
            tbl = pa.table(cols)
            if writer is None:
                writer = pq.ParquetWriter(str(parquet_path), tbl.schema, compression="snappy")
            writer.write_table(tbl)

    if writer is not None:
        writer.close()

    j_mb = jsonl_path.stat().st_size / (1024 * 1024)
    p_mb = parquet_path.stat().st_size / (1024 * 1024)
    manifest = {
        "profile": profile_name,
        "rows": rows,
        "jsonl_path": str(jsonl_path.relative_to(ROOT)),
        "jsonl_mb": round(j_mb, 2),
        "parquet_path": str(parquet_path.relative_to(ROOT)),
        "parquet_mb": round(p_mb, 2),
        "total_mb": round(j_mb + p_mb, 2),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


def main() -> int:
    ap = argparse.ArgumentParser(description="Build scale token-matrix artifacts in artifacts/.")
    ap.add_argument("--profile", choices=tuple(PROFILES.keys()), default="smoke")
    ap.add_argument("--plan-only", action="store_true")
    args = ap.parse_args()

    if args.plan_only:
        print(json.dumps(_plan(args.profile), indent=2))
        return 0
    _generate(args.profile)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
