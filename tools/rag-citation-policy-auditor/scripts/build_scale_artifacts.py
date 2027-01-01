#!/usr/bin/env python3
"""Deterministic multi-tier scale artifact builder (smoke / standard / enterprise) with JSONL + SQLite + Parquet."""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rag_auditor.generator import LANGUAGES, SCENARIOS, generate_case  # noqa: E402
from rag_auditor.pipeline import default_policy_engine, run_audit  # noqa: E402
from rag_auditor.schemas import AuditRequest  # noqa: E402


@dataclass(frozen=True)
class ScaleProfile:
    name: str
    total_cases: int
    est_bytes_per_case: int
    shards: int
    eval_slice: int
    description: str


PROFILES: dict[str, ScaleProfile] = {
    "smoke": ScaleProfile(
        name="smoke",
        total_cases=55_000,
        est_bytes_per_case=920,
        shards=2,
        eval_slice=800,
        description="End-to-end verified multilingual audit corpus (~55 MB JSONL + SQLite + Parquet index).",
    ),
    "standard": ScaleProfile(
        name="standard",
        total_cases=580_000,
        est_bytes_per_case=930,
        shards=8,
        eval_slice=6_000,
        description="Staging compliance & retrieval benchmark (~600-660 MB sharded JSONL + SQLite + Parquet).",
    ),
    "enterprise": ScaleProfile(
        name="enterprise",
        total_cases=1_150_000,
        est_bytes_per_case=940,
        shards=16,
        eval_slice=16_000,
        description="Full 1.15M+ EN/HI/MR/Hinglish legal & RAG grounding corpus (~1.20-1.35 GB incl. SQLite + Parquet).",
    ),
}

_AUDIT_NOTE = (
    "Deterministic multilingual RAG grounding evaluation case spanning consumer rights, "
    "commercial SaaS legal risk, citation integrity, and cross-script entity alignment."
)


def _plan(profile: ScaleProfile) -> dict[str, object]:
    raw_bytes = profile.total_cases * profile.est_bytes_per_case
    raw_mb = round(raw_bytes / (1024 * 1024), 1)
    sqlite_est_mb = round((profile.total_cases * 260) / (1024 * 1024), 1)
    parquet_est_mb = round((profile.total_cases * 180) / (1024 * 1024), 1)
    total_mb = round(raw_mb + sqlite_est_mb + parquet_est_mb, 1)
    return {
        "profile": profile.name,
        "description": profile.description,
        "total_cases": profile.total_cases,
        "languages": [lg.value for lg in LANGUAGES],
        "scenarios": len(SCENARIOS),
        "shards": profile.shards,
        "estimated_jsonl_mb": raw_mb,
        "estimated_sqlite_mb": sqlite_est_mb,
        "estimated_parquet_mb": parquet_est_mb,
        "estimated_total_mb": total_mb,
        "estimated_total_gb": round(total_mb / 1024.0, 3),
        "eval_slice": profile.eval_slice,
        "output_dir": str(ROOT / "artifacts" / f"scale_{profile.name}"),
    }


def _build(profile: ScaleProfile, *, seed: int) -> dict[str, object]:
    out_dir = ROOT / "artifacts" / f"scale_{profile.name}"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("multilingual_shard_*.jsonl"):
        old.unlink()
    db_path = out_dir / "audit_index.db"
    if db_path.exists():
        db_path.unlink()
    pq_path = out_dir / "audit_index.parquet"
    if pq_path.exists():
        pq_path.unlink()

    rng = random.Random(seed)
    engine = default_policy_engine(ROOT / "policies")
    t0 = time.perf_counter()

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        "CREATE TABLE eval_index (case_id TEXT PRIMARY KEY, language TEXT, scenario TEXT, "
        "expected_flagged INTEGER, shard INTEGER, answer_chars INTEGER, source_chars INTEGER, doc_ref TEXT)"
    )

    per_shard = profile.total_cases // profile.shards
    written = 0
    eval_checked = 0
    eval_ok = 0
    shard_names: list[str] = []
    pq_rows: dict[str, list[object]] = {
        "case_id": [],
        "language": [],
        "scenario": [],
        "expected_flagged": [],
        "shard": [],
        "answer_chars": [],
    }
    db_batch: list[tuple[object, ...]] = []

    for shard_idx in range(profile.shards):
        shard_path = out_dir / f"multilingual_shard_{shard_idx:02d}.jsonl"
        shard_names.append(shard_path.name)
        count = per_shard if shard_idx < profile.shards - 1 else (profile.total_cases - written)
        buf: list[str] = []
        for _ in range(count):
            written += 1
            lang = LANGUAGES[written % len(LANGUAGES)]
            scen = SCENARIOS[(written // len(LANGUAGES)) % len(SCENARIOS)]
            case = generate_case(written, lang, scen, rng, include_hard_cases=True)
            rec = {
                "case_id": case.case_id,
                "language": case.language.value,
                "scenario": case.scenario,
                "expected_flagged": case.expected_flagged,
                "policy_packs": list(case.policy_packs),
                "document_ref": case.document_ref,
                "source_text": case.source_text,
                "answer_text": case.answer_text,
                "metadata": {
                    "shard": shard_idx,
                    "seed": seed,
                    "audit_note": _AUDIT_NOTE,
                    "jurisdiction": "IN / Global",
                    "domain": "consumer_rights" if "dark_pattern" in scen else "legal_rag",
                },
            }
            buf.append(json.dumps(rec, ensure_ascii=False))
            db_batch.append(
                (
                    case.case_id,
                    case.language.value,
                    case.scenario,
                    int(case.expected_flagged),
                    shard_idx,
                    len(case.answer_text),
                    len(case.source_text),
                    case.document_ref,
                )
            )
            pq_rows["case_id"].append(case.case_id)
            pq_rows["language"].append(case.language.value)
            pq_rows["scenario"].append(case.scenario)
            pq_rows["expected_flagged"].append(case.expected_flagged)
            pq_rows["shard"].append(shard_idx)
            pq_rows["answer_chars"].append(len(case.answer_text))

            if eval_checked < profile.eval_slice:
                eval_checked += 1
                res = run_audit(
                    AuditRequest(
                        source_text=case.source_text,
                        answer_text=case.answer_text,
                        policy_packs=list(case.policy_packs),
                        language=case.language,
                        persist=False,
                    ),
                    policy_engine=engine,
                    record_metrics=False,
                )
                pred_flagged = res.summary.compliance_status != "PASS"
                if pred_flagged == case.expected_flagged:
                    eval_ok += 1

            if len(buf) >= 2000:
                with shard_path.open("a", encoding="utf-8") as sf:
                    sf.write("\n".join(buf) + "\n")
                conn.executemany("INSERT INTO eval_index VALUES (?, ?, ?, ?, ?, ?, ?, ?)", db_batch)
                buf.clear()
                db_batch.clear()
        if buf:
            with shard_path.open("a", encoding="utf-8") as sf:
                sf.write("\n".join(buf) + "\n")
            conn.executemany("INSERT INTO eval_index VALUES (?, ?, ?, ?, ?, ?, ?, ?)", db_batch)
            buf.clear()
            db_batch.clear()

    conn.execute("CREATE INDEX idx_eval_lang_scen ON eval_index(language, scenario)")
    conn.commit()
    conn.close()

    parquet_written = False
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq

        table = pa.table(pq_rows)
        pq.write_table(table, str(pq_path), compression="snappy")
        parquet_written = True
    except ImportError:
        parquet_written = False

    total_bytes = sum(p.stat().st_size for p in out_dir.iterdir() if p.is_file())
    elapsed = round(time.perf_counter() - t0, 2)
    manifest = {
        "profile": profile.name,
        "seed": seed,
        "total_cases": written,
        "shards": shard_names,
        "sqlite_index": db_path.name,
        "parquet_index": pq_path.name if parquet_written else None,
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "eval_slice_checked": eval_checked,
        "eval_slice_accuracy": round(eval_ok / max(1, eval_checked), 4),
        "elapsed_seconds": elapsed,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Build multilingual RAG audit scale datasets into artifacts/.")
    ap.add_argument("--profile", choices=tuple(PROFILES), default="smoke")
    ap.add_argument("--seed", type=int, default=202604)
    ap.add_argument("--plan-only", action="store_true")
    args = ap.parse_args()

    profile = PROFILES[args.profile]
    if args.plan_only:
        print(json.dumps(_plan(profile), indent=2))
        return 0

    print(json.dumps(_build(profile, seed=args.seed), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
