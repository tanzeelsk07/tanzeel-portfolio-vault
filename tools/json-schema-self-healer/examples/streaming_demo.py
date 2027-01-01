#!/usr/bin/env python3
"""Runnable streaming token-by-token healing example."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from json_healer.coding_eval import get_preset_schema  # noqa: E402
from json_healer.schemas import HealingPolicy  # noqa: E402
from json_healer.streaming import StreamingJsonHealer  # noqa: E402


def main() -> int:
    streamer = StreamingJsonHealer(
        schema=get_preset_schema("sql_query_call"),
        policy=HealingPolicy.PERMISSIVE,
    )
    deltas = [
        '```json\n{"function": "execute_readonly_sql", ',
        '"arguments": {"dialect": "PostgreSQL", ',
        '"sql": "SELECT id, amount FROM ledger LIMIT 10", ',
        '"limit": "10"}}\n```',
    ]
    for delta in deltas:
        snap = streamer.feed(delta)
        print(f"chunk={snap.chunk_count} chars={snap.total_chars} status={snap.response.status} ok={snap.response.ok}")
    final = streamer.finalize(include_diff=True, include_patch=True)
    print(f"FINAL ok={final.ok} confidence={final.confidence} patch_ops={len(final.patch)}")
    print(final.repaired_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
