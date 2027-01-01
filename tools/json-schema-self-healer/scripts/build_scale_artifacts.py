#!/usr/bin/env python3
"""Deterministic multi-tier scale artifact builder (smoke / standard / enterprise)."""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from json_healer.coding_eval import get_preset_schema  # noqa: E402
from json_healer.generator import ALL_TAXONOMIES, generate_case  # noqa: E402
from json_healer.pipeline import heal_document  # noqa: E402
from json_healer.schemas import HealingPolicy  # noqa: E402


@dataclass(frozen=True)
class ScaleProfile:
    name: str
    total_payloads: int
    avg_record_bytes: int
    shards: int
    description: str
    eval_sample_limit: int


PROFILES: dict[str, ScaleProfile] = {
    "smoke": ScaleProfile(
        name="smoke",
        total_payloads=55_000,
        avg_record_bytes=1_180,
        shards=2,
        description="Fast end-to-end verification artifact (~60-75 MB JSONL + healed outputs).",
        eval_sample_limit=2_400,
    ),
    "standard": ScaleProfile(
        name="standard",
        total_payloads=520_000,
        avg_record_bytes=1_220,
        shards=8,
        description="Staging load/eval benchmark dataset (~620-680 MB sharded JSONL).",
        eval_sample_limit=12_000,
    ),
    "enterprise": ScaleProfile(
        name="enterprise",
        total_payloads=1_100_000,
        avg_record_bytes=1_220,
        shards=16,
        description="Full 1.1M+ adversarial payload corpus (~1.25-1.45 GB sharded JSONL).",
        eval_sample_limit=24_000,
    ),
}

_TRACE_PADDING = (
    "Model emitted structured tool-call output following static audit pass over module "
    "compilation diagnostics; payload captured verbatim prior to lexer normalization."
)


def _format_plan(profile: ScaleProfile) -> dict[str, object]:
    est_bytes = profile.total_payloads * profile.avg_record_bytes
    est_mb = round(est_bytes / (1024 * 1024), 1)
    est_gb = round(est_mb / 1024, 3)
    return {
        "profile": profile.name,
        "description": profile.description,
        "total_payloads": profile.total_payloads,
        "shards": profile.shards,
        "taxonomies": len(ALL_TAXONOMIES),
        "estimated_raw_mb": est_mb,
        "estimated_raw_gb": est_gb,
        "eval_sample_limit": profile.eval_sample_limit,
        "output_dir": str(ROOT / "artifacts" / f"scale_{profile.name}"),
    }


def _build_profile(profile: ScaleProfile, *, seed: int) -> dict[str, object]:
    out_dir = ROOT / "artifacts" / f"scale_{profile.name}"
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    schema = get_preset_schema("defect_report")

    t0 = time.perf_counter()
    per_shard = profile.total_payloads // profile.shards
    total_bytes = 0
    written = 0
    healed_ok = 0
    eval_checked = 0
    shard_files: list[str] = []

    eval_out = out_dir / "healed_eval_slice.jsonl"
    with eval_out.open("w", encoding="utf-8") as eval_fh:
        for shard_idx in range(profile.shards):
            shard_path = out_dir / f"adversarial_shard_{shard_idx:02d}.jsonl"
            shard_files.append(shard_path.name)
            count = per_shard if shard_idx < profile.shards - 1 else (profile.total_payloads - written)
            buf: list[str] = []
            for _ in range(count):
                written += 1
                tax = ALL_TAXONOMIES[written % len(ALL_TAXONOMIES)]
                case = generate_case(written, tax, rng, realistic_hard_cases=True)
                record = {
                    "case_id": case.case_id,
                    "taxonomy": case.taxonomy,
                    "expected_recoverable": case.expected_recoverable,
                    "preset": case.preset,
                    "model_family": ("llama-3-70b", "gpt-4o-mini", "qwen-2.5-coder", "deepseek-v3")[written % 4],
                    "attempt": (written % 3) + 1,
                    "temperature": (0.0, 0.2, 0.6, 0.9)[written % 4],
                    "context_note": _TRACE_PADDING,
                    "prompt_hash": f"{(written * 2654435761) & 0xFFFFFFFF:08x}",
                    "raw": case.raw,
                    "expected_contract": {
                        "required": ["tool", "severity", "line", "fix"],
                        "severity_enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
                        "policy_tested": "permissive",
                        "schema_version": "draft-2020-12",
                    },
                    "capture_metadata": {
                        "stream_truncated": tax in {"truncated_closing_brace", "severe_mid_key_truncation"},
                        "contains_fence": "```" in case.raw,
                        "byte_length": len(case.raw.encode("utf-8")),
                        "source_shard": shard_idx,
                        "suite_seed": seed,
                        "eval_bucket": f"bucket_{written % 16:02d}",
                        "annotation_notes": "Synthetic deterministic adversarial fixture for parser throughput and abstention testing.",
                    },
                }
                buf.append(json.dumps(record, ensure_ascii=False))
                if eval_checked < profile.eval_sample_limit:
                    eval_checked += 1
                    res = heal_document(
                        case.raw,
                        schema,
                        policy=HealingPolicy.PERMISSIVE,
                        include_diff=False,
                        include_patch=True,
                        record_metrics=False,
                    )
                    if res.ok:
                        healed_ok += 1
                    eval_fh.write(
                        json.dumps(
                            {
                                "case_id": case.case_id,
                                "taxonomy": case.taxonomy,
                                "status": res.status,
                                "ok": res.ok,
                                "confidence": res.confidence,
                                "patch_ops": len(res.patch),
                                "repairs": res.repairs,
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
                if len(buf) >= 2000:
                    chunk = "\n".join(buf) + "\n"
                    with shard_path.open("a", encoding="utf-8") as sf:
                        sf.write(chunk)
                    buf.clear()
            if buf:
                with shard_path.open("a", encoding="utf-8") as sf:
                    sf.write("\n".join(buf) + "\n")
            total_bytes += shard_path.stat().st_size

    total_bytes += eval_out.stat().st_size
    elapsed = round(time.perf_counter() - t0, 2)
    manifest = {
        "profile": profile.name,
        "seed": seed,
        "total_payloads": written,
        "shards": shard_files,
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "eval_slice_checked": eval_checked,
        "eval_slice_healed_ok": healed_ok,
        "eval_slice_ok_rate": round(healed_ok / max(1, eval_checked), 4),
        "elapsed_seconds": elapsed,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Build deterministic adversarial scale datasets into artifacts/.")
    ap.add_argument("--profile", choices=tuple(PROFILES), default="smoke")
    ap.add_argument("--seed", type=int, default=202603)
    ap.add_argument("--plan-only", action="store_true", help="Print sizing math without writing files.")
    args = ap.parse_args()

    profile = PROFILES[args.profile]
    if args.plan_only:
        print(json.dumps(_format_plan(profile), indent=2))
        return 0

    out_dir = ROOT / "artifacts" / f"scale_{profile.name}"
    if out_dir.exists():
        for existing in out_dir.glob("adversarial_shard_*.jsonl"):
            existing.unlink()

    manifest = _build_profile(profile, seed=args.seed)
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
