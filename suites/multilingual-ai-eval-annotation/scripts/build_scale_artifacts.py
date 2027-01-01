#!/usr/bin/env python3
"""Deterministic multi-tier scale artifact builder (JSONL + Snappy Parquet + SQLite WAL)."""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

PROFILES: dict[str, dict[str, Any]] = {
    "smoke": {
        "rows": 140_000,
        "jsonl_bpr": 384,
        "parquet_bpr": 8,
        "sqlite_bpr": 110,
        "description": "End-to-end verification (~66-70 MB across JSONL + Parquet + SQLite).",
    },
    "standard": {
        "rows": 1_850_000,
        "jsonl_bpr": 384,
        "parquet_bpr": 8,
        "sqlite_bpr": 110,
        "description": "Standard RLHF & EN/HI/MR evaluation corpus (~880-900 MB).",
    },
    "enterprise": {
        "rows": 4_000_000,
        "jsonl_bpr": 384,
        "parquet_bpr": 8,
        "sqlite_bpr": 110,
        "description": "Enterprise 4.0M pairwise preferences + ratings + coding traces (~1.90-1.95 GB).",
    },
}

_LANGS = ("en", "hi", "mr", "hinglish", "mr_en")
_MODELS = ("model-alpha-70b", "model-bravo-34b", "model-charlie-8b", "model-delta-72b")
_DOMAINS = ("coding_python", "coding_ue5_cpp", "legal_consumer", "fintech_support", "multilingual_qa")
_SNIPPETS = (
    "Check UPROPERTY lifecycle on UActorComponent before AsyncTask.",
    "5 कार्य दिवसों के बाद भी मेरा रिफंड लंबित क्यों दिख रहा है?",
    "दूरच्या एक्टर्सवर प्रत्येक फ्रेममध्ये Tick चालू आहे का ते तपासा.",
    "Mera refund 5 din se pending hai, please update status.",
    "Verify SQL DELETE statement always includes a bounded WHERE predicate.",
)


def _plan(profile: str) -> dict[str, Any]:
    cfg = PROFILES[profile]
    rows = int(cfg["rows"])
    j_mb = (rows * int(cfg["jsonl_bpr"])) / (1024 * 1024)
    p_mb = (rows * int(cfg["parquet_bpr"])) / (1024 * 1024)
    s_mb = (rows * int(cfg["sqlite_bpr"])) / (1024 * 1024)
    return {
        "profile": profile,
        "description": cfg["description"],
        "rows": rows,
        "estimated_jsonl_mb": round(j_mb, 2),
        "estimated_parquet_mb": round(p_mb, 2),
        "estimated_sqlite_mb": round(s_mb, 2),
        "estimated_total_mb": round(j_mb + p_mb + s_mb, 2),
        "output_dir": str(ROOT / "artifacts" / profile),
    }


def _generate(profile: str, *, seed: int = 202706) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    cfg = PROFILES[profile]
    rows = int(cfg["rows"])
    out_dir = ROOT / "artifacts" / profile
    out_dir.mkdir(parents=True, exist_ok=True)

    jsonl_path = out_dir / "rlhf_preferences.jsonl"
    parquet_path = out_dir / "rlhf_preferences.parquet"
    sqlite_path = out_dir / "rlhf_preferences.db"
    if sqlite_path.exists():
        sqlite_path.unlink()

    conn = sqlite3.connect(str(sqlite_path))
    conn.execute("PRAGMA journal_mode=OFF;")
    conn.execute("PRAGMA synchronous=OFF;")
    conn.execute(
        """
        CREATE TABLE pairwise_corpus (
          task_id TEXT, annotator_id TEXT, domain TEXT, language TEXT,
          model_a TEXT, model_b TEXT, outcome TEXT, confidence REAL,
          dwell_s REAL, rubric_score REAL
        )
        """
    )

    rng = random.Random(seed)
    outcomes = ("a", "b", "tie")
    batch_sql: list[tuple[Any, ...]] = []
    cols: dict[str, list[Any]] = {
        "task_id": [], "annotator_id": [], "domain": [], "language": [],
        "model_a": [], "model_b": [], "outcome": [], "confidence": [],
        "dwell_s": [], "rubric_score": [],
    }
    writer: pq.ParquetWriter | None = None
    chunk = 20_000

    with jsonl_path.open("w", encoding="utf-8") as fh:
        for i in range(rows):
            lang = _LANGS[i % len(_LANGS)]
            dom = _DOMAINS[(i * 3) % len(_DOMAINS)]
            ma = _MODELS[i % len(_MODELS)]
            mb = _MODELS[(i + 1 + (i % 3)) % len(_MODELS)]
            outc = outcomes[(i * 7 + (i >> 3)) % 3]
            conf = round(0.55 + (i % 44) * 0.01, 2)
            dwell = round(6.0 + (i % 90) * 0.9, 1)
            score = round(2.5 + (i % 25) * 0.1, 2)
            tid = f"rlhf-{i + 1:07d}"
            aid = f"ann-{(i % 24) + 1:02d}"
            rec = {
                "task_id": tid,
                "annotator_id": aid,
                "domain": dom,
                "language": lang,
                "model_a": ma,
                "model_b": mb,
                "outcome": outc,
                "confidence": conf,
                "dwell_s": dwell,
                "rubric_score": score,
                "prompt_excerpt": _SNIPPETS[i % len(_SNIPPETS)],
                "seed_hash": f"{rng.getrandbits(32):08x}",
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            batch_sql.append((tid, aid, dom, lang, ma, mb, outc, conf, dwell, score))

            cols["task_id"].append(tid)
            cols["annotator_id"].append(aid)
            cols["domain"].append(dom)
            cols["language"].append(lang)
            cols["model_a"].append(ma)
            cols["model_b"].append(mb)
            cols["outcome"].append(outc)
            cols["confidence"].append(conf)
            cols["dwell_s"].append(dwell)
            cols["rubric_score"].append(score)

            if len(batch_sql) >= chunk:
                conn.executemany("INSERT INTO pairwise_corpus VALUES (?,?,?,?,?,?,?,?,?,?)", batch_sql)
                batch_sql.clear()
                tbl = pa.table(cols)
                if writer is None:
                    writer = pq.ParquetWriter(str(parquet_path), tbl.schema, compression="snappy")
                writer.write_table(tbl)
                for lst in cols.values():
                    lst.clear()

        if batch_sql:
            conn.executemany("INSERT INTO pairwise_corpus VALUES (?,?,?,?,?,?,?,?,?,?)", batch_sql)
            tbl = pa.table(cols)
            if writer is None:
                writer = pq.ParquetWriter(str(parquet_path), tbl.schema, compression="snappy")
            writer.write_table(tbl)

    conn.commit()
    conn.close()
    if writer is not None:
        writer.close()

    j_mb = jsonl_path.stat().st_size / (1024 * 1024)
    p_mb = parquet_path.stat().st_size / (1024 * 1024)
    s_mb = sqlite_path.stat().st_size / (1024 * 1024)
    manifest = {
        "profile": profile,
        "rows": rows,
        "jsonl_mb": round(j_mb, 2),
        "parquet_mb": round(p_mb, 2),
        "sqlite_mb": round(s_mb, 2),
        "total_mb": round(j_mb + p_mb + s_mb, 2),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Suite 1 scale datasets inside artifacts/.")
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
