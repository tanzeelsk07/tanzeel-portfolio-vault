"""Deterministic Unreal Insights synthetic frame-trace generator."""

from __future__ import annotations

import random
from typing import Literal

from ue5_qa.schemas import FrameSample

TraceScenario = Literal[
    "balanced",
    "gamethread_bound",
    "renderthread_bound",
    "rhi_bound",
    "gpu_bound",
    "mixed_bound",
    "hitchy_combat",
    "regressed_candidate",
]


def generate_frames(
    count: int,
    *,
    scenario: TraceScenario = "balanced",
    seed: int = 42,
    base_memory_mb: float = 3420.0,
) -> list[FrameSample]:
    """Generate deterministic UE5 frame telemetry samples for tests, demos, and benchmarks."""
    rng = random.Random(seed)
    frames: list[FrameSample] = []

    for idx in range(count):
        wave = 0.35 * ((idx % 24) / 24.0)
        gt = 5.4 + rng.gauss(0.0, 0.45) + wave
        rt = 4.6 + rng.gauss(0.0, 0.35)
        rhi = 2.4 + rng.gauss(0.0, 0.25)
        gpu = 7.2 + rng.gauss(0.0, 0.50) + wave
        draw_calls = int(1420 + rng.randint(-120, 180))
        niagara = int(4200 + rng.randint(-600, 1100))
        overdraw = 1.65 + rng.uniform(-0.2, 0.35)
        gc_ms = 0.0
        pso = 0
        mem_mb = base_memory_mb + rng.uniform(-18.0, 42.0) + (idx * 0.04)
        net_kbps = 16.5 + rng.uniform(-2.0, 3.2)

        if scenario == "gamethread_bound":
            gt = 15.8 + rng.uniform(-1.0, 2.5)
            rt = 6.2 + rng.uniform(-0.4, 0.7)
            gpu = 8.4 + rng.uniform(-0.5, 0.8)
        elif scenario == "renderthread_bound":
            gt = 7.1 + rng.uniform(-0.5, 0.6)
            rt = 15.1 + rng.uniform(-0.9, 2.2)
            rhi = 5.8 + rng.uniform(-0.4, 0.6)
            gpu = 9.0 + rng.uniform(-0.6, 0.7)
        elif scenario == "rhi_bound":
            gt = 6.5 + rng.uniform(-0.4, 0.5)
            rt = 7.2 + rng.uniform(-0.5, 0.6)
            rhi = 14.8 + rng.uniform(-0.8, 2.1)
            gpu = 8.5 + rng.uniform(-0.5, 0.8)
        elif scenario == "gpu_bound":
            gt = 6.2 + rng.uniform(-0.4, 0.5)
            rt = 6.8 + rng.uniform(-0.4, 0.6)
            gpu = 18.4 + rng.uniform(-1.2, 3.0)
            draw_calls = int(2180 + rng.randint(-140, 260))
        elif scenario == "mixed_bound":
            shared = 13.6 + rng.uniform(-0.6, 1.4)
            gt = shared + rng.uniform(-0.35, 0.35)
            rt = shared + rng.uniform(-0.35, 0.35)
            gpu = shared - 1.5 + rng.uniform(-0.4, 0.4)
        elif scenario == "hitchy_combat":
            if idx % 75 == 19:
                gc_ms = 14.5 + rng.uniform(0.0, 7.5)
                gt += gc_ms
            elif idx % 95 == 41:
                pso = rng.randint(2, 5)
                rt += 16.0 + rng.uniform(0.0, 9.0)
                gpu += 8.0
            elif idx % 60 == 52:
                niagara = rng.randint(24000, 38000)
                draw_calls = rng.randint(2750, 3450)
                overdraw = 4.2 + rng.uniform(0.1, 1.4)
                gpu += 14.5 + rng.uniform(0.0, 5.5)
        elif scenario == "regressed_candidate":
            gt += 2.6 + rng.uniform(0.0, 0.9)
            rt += 1.9 + rng.uniform(0.0, 0.8)
            gpu += 3.8 + rng.uniform(0.0, 1.4)
            mem_mb += 760.0
            overdraw += 1.35
            if idx % 55 == 12:
                gc_ms = 15.2 + rng.uniform(0.0, 5.0)
                gt += gc_ms
            if idx % 70 == 33:
                pso = 3
                rt += 14.0

        gt = max(0.5, gt)
        rt = max(0.4, rt)
        rhi = max(0.3, rhi)
        gpu = max(0.6, gpu)
        frame_ms = max(gt, rt, rhi, gpu) + rng.uniform(0.35, 1.15)

        frames.append(
            FrameSample(
                frame_index=idx,
                frame_time_ms=round(frame_ms, 3),
                game_thread_ms=round(gt, 3),
                render_thread_ms=round(rt, 3),
                rhi_thread_ms=round(rhi, 3),
                gpu_time_ms=round(gpu, 3),
                draw_calls=max(100, draw_calls),
                niagara_particles=max(0, niagara),
                overdraw_ratio=round(max(0.2, overdraw), 3),
                memory_mb=round(max(256.0, mem_mb), 2),
                gc_pause_ms=round(gc_ms, 3),
                pso_compiles=pso,
                net_kbps=round(max(0.5, net_kbps), 2),
            )
        )

    return frames
