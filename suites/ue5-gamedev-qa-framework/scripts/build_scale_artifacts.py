"""Deterministic multi-tier scale artifact builder (smoke, standard, enterprise)."""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

import duckdb
import pyarrow as pa  # type: ignore[import-untyped]
import pyarrow.parquet as pq  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parent.parent

# Calibrated bytes-per-row estimates for Snappy Parquet + JSONL + DuckDB summary index.
PROFILES: dict[str, dict[str, float | int]] = {
    "smoke": {
        "total_rows": 320_000,
        "jsonl_rows": 210_000,
        "chunk_size": 40_000,
        "bpr_parquet": 30.96,
        "bpr_jsonl": 301.69,
        "duckdb_overhead_mb": 0.51,
    },
    "standard": {
        "total_rows": 4_200_000,
        "jsonl_rows": 2_200_000,
        "chunk_size": 100_000,
        "bpr_parquet": 30.96,
        "bpr_jsonl": 301.69,
        "duckdb_overhead_mb": 2.0,
    },
    "enterprise": {
        "total_rows": 10_500_000,
        "jsonl_rows": 5_000_000,
        "chunk_size": 125_000,
        "bpr_parquet": 30.96,
        "bpr_jsonl": 301.69,
        "duckdb_overhead_mb": 4.0,
    },
}

BUILDS = ("ue54-baseline", "ue54-combat-rc1", "ue54-vfx-opt", "uefn-citadel-v3")


def estimate_plan(profile_name: str) -> dict[str, float | int | str]:
    cfg = PROFILES[profile_name]
    pq_mb = (int(cfg["total_rows"]) * float(cfg["bpr_parquet"])) / (1024 * 1024)
    jsonl_mb = (int(cfg["jsonl_rows"]) * float(cfg["bpr_jsonl"])) / (1024 * 1024)
    db_mb = float(cfg["duckdb_overhead_mb"])
    return {
        "profile": profile_name,
        "total_rows": int(cfg["total_rows"]),
        "jsonl_rows": int(cfg["jsonl_rows"]),
        "estimated_parquet_mb": round(pq_mb, 2),
        "estimated_jsonl_mb": round(jsonl_mb, 2),
        "estimated_duckdb_mb": round(db_mb, 2),
        "estimated_total_mb": round(pq_mb + jsonl_mb + db_mb, 2),
    }


def build_artifacts(profile_name: str, out_dir: Path, seed: int = 2027) -> dict[str, float | int | str]:
    cfg = PROFILES[profile_name]
    total_rows = int(cfg["total_rows"])
    jsonl_rows = int(cfg["jsonl_rows"])
    chunk_size = int(cfg["chunk_size"])

    out_dir.mkdir(parents=True, exist_ok=True)
    pq_path = out_dir / f"ue5_telemetry_{profile_name}.parquet"
    jsonl_path = out_dir / f"ue5_telemetry_{profile_name}.jsonl"
    db_path = out_dir / f"ue5_summary_{profile_name}.duckdb"

    rng = random.Random(seed)
    schema = pa.schema(
        [
            ("build_id", pa.string()),
            ("frame_index", pa.int64()),
            ("frame_time_ms", pa.float32()),
            ("game_thread_ms", pa.float32()),
            ("render_thread_ms", pa.float32()),
            ("rhi_thread_ms", pa.float32()),
            ("gpu_time_ms", pa.float32()),
            ("draw_calls", pa.int32()),
            ("niagara_particles", pa.int32()),
            ("overdraw_ratio", pa.float32()),
            ("memory_mb", pa.float32()),
            ("gc_pause_ms", pa.float32()),
            ("pso_compiles", pa.int16()),
            ("net_kbps", pa.float32()),
        ]
    )

    writer = pq.ParquetWriter(str(pq_path), schema=schema, compression="snappy")
    written = 0
    with jsonl_path.open("w", encoding="utf-8") as jhandle:
        while written < total_rows:
            n = min(chunk_size, total_rows - written)
            builds: list[str] = []
            idxs: list[int] = []
            ft: list[float] = []
            gt: list[float] = []
            rt: list[float] = []
            rhi: list[float] = []
            gpu: list[float] = []
            dc: list[int] = []
            np_cnt: list[int] = []
            od: list[float] = []
            mem: list[float] = []
            gc: list[float] = []
            pso: list[int] = []
            net: list[float] = []
            for j in range(n):
                idx = written + j
                b = BUILDS[idx & 3]
                g = round(5.2 + rng.random() * 6.5, 3)
                r = round(4.4 + rng.random() * 5.8, 3)
                rh = round(2.1 + rng.random() * 3.4, 3)
                gp = round(6.8 + rng.random() * 8.9, 3)
                gc_val = round(10.0 + rng.random() * 14.0, 2) if (idx % 1200 == 17) else 0.0
                pso_val = 2 if (idx % 1800 == 43) else 0
                f_ms = round(max(g + gc_val, r + pso_val * 5.0, rh, gp) + 0.55, 3)
                d_val = 1200 + int(rng.random() * 1450)
                p_val = 3000 + int(rng.random() * 16000)
                o_val = round(1.1 + rng.random() * 2.9, 3)
                m_val = round(3100.0 + rng.random() * 1400.0, 2)
                n_val = round(12.0 + rng.random() * 14.0, 2)
                builds.append(b)
                idxs.append(idx)
                ft.append(f_ms)
                gt.append(g)
                rt.append(r)
                rhi.append(rh)
                gpu.append(gp)
                dc.append(d_val)
                np_cnt.append(p_val)
                od.append(o_val)
                mem.append(m_val)
                gc.append(gc_val)
                pso.append(pso_val)
                net.append(n_val)
                if idx < jsonl_rows:
                    jhandle.write(
                        f'{{"build_id":"{b}","frame_index":{idx},"frame_time_ms":{f_ms},"game_thread_ms":{g},'
                        f'"render_thread_ms":{r},"rhi_thread_ms":{rh},"gpu_time_ms":{gp},"draw_calls":{d_val},'
                        f'"niagara_particles":{p_val},"overdraw_ratio":{o_val},"memory_mb":{m_val},'
                        f'"gc_pause_ms":{gc_val},"pso_compiles":{pso_val},"net_kbps":{n_val}}}\n'
                    )
            table = pa.table(
                {
                    "build_id": builds,
                    "frame_index": idxs,
                    "frame_time_ms": pa.array(ft, type=pa.float32()),
                    "game_thread_ms": pa.array(gt, type=pa.float32()),
                    "render_thread_ms": pa.array(rt, type=pa.float32()),
                    "rhi_thread_ms": pa.array(rhi, type=pa.float32()),
                    "gpu_time_ms": pa.array(gpu, type=pa.float32()),
                    "draw_calls": pa.array(dc, type=pa.int32()),
                    "niagara_particles": pa.array(np_cnt, type=pa.int32()),
                    "overdraw_ratio": pa.array(od, type=pa.float32()),
                    "memory_mb": pa.array(mem, type=pa.float32()),
                    "gc_pause_ms": pa.array(gc, type=pa.float32()),
                    "pso_compiles": pa.array(pso, type=pa.int16()),
                    "net_kbps": pa.array(net, type=pa.float32()),
                },
                schema=schema,
            )
            writer.write_table(table)
            written += n
    writer.close()

    if db_path.exists():
        db_path.unlink()
    conn = duckdb.connect(str(db_path))
    conn.execute(
        f"""
        CREATE TABLE telemetry_summary AS
        SELECT
            build_id,
            COUNT(*) AS frame_count,
            AVG(frame_time_ms) AS avg_frame_ms,
            QUANTILE_CONT(frame_time_ms, 0.95) AS p95_frame_ms,
            QUANTILE_CONT(frame_time_ms, 0.99) AS p99_frame_ms,
            MAX(memory_mb) AS peak_memory_mb,
            SUM(CASE WHEN gc_pause_ms >= 8.0 THEN 1 ELSE 0 END) AS gc_spikes
        FROM read_parquet('{pq_path.as_posix()}')
        GROUP BY build_id
        ORDER BY build_id
        """
    )
    conn.close()

    pq_mb = pq_path.stat().st_size / (1024 * 1024)
    jl_mb = jsonl_path.stat().st_size / (1024 * 1024)
    db_mb = db_path.stat().st_size / (1024 * 1024)
    summary = {
        "profile": profile_name,
        "total_rows": total_rows,
        "jsonl_rows": min(total_rows, jsonl_rows),
        "parquet_mb": round(pq_mb, 2),
        "jsonl_mb": round(jl_mb, 2),
        "duckdb_mb": round(db_mb, 2),
        "total_mb": round(pq_mb + jl_mb + db_mb, 2),
        "parquet_bpr": round(pq_path.stat().st_size / total_rows, 2),
        "jsonl_bpr": round(jsonl_path.stat().st_size / max(1, min(total_rows, jsonl_rows)), 2),
        "hours_at_60fps": round(total_rows / (60.0 * 3600.0), 2),
        "estimated_shards_enterprise": int(math.ceil(total_rows / 1_000_000)),
    }
    (out_dir / f"manifest_{profile_name}.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build UE5 telemetry scale artifacts into gitignored artifacts/.")
    parser.add_argument("--profile", choices=list(PROFILES.keys()), default="smoke")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "artifacts" / "scale")
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()

    if args.plan_only:
        print(json.dumps(estimate_plan(args.profile), indent=2))
        return

    print(json.dumps(build_artifacts(args.profile, args.output_dir), indent=2))


if __name__ == "__main__":
    main()
