"""Incremental streaming JSON snapshot healer for token-by-token LLM output streams."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .pipeline import heal_document
from .schemas import HealingPolicy, HealResponse


@dataclass
class StreamSnapshot:
    chunk_count: int
    total_chars: int
    response: HealResponse


class StreamingJsonHealer:
    """Buffers incremental LLM text deltas and produces deterministic partial/final snapshots."""

    def __init__(
        self,
        schema: dict[str, Any] | None = None,
        *,
        policy: HealingPolicy = HealingPolicy.STRICT,
        max_depth: int = 64,
    ) -> None:
        self._schema = schema
        self._policy = policy
        self._max_depth = max_depth
        self._chunks: list[str] = []
        self._last_snapshot: HealResponse | None = None

    @property
    def buffer(self) -> str:
        return "".join(self._chunks)

    def feed(self, delta: str, *, include_diff: bool = False) -> StreamSnapshot:
        """Append one streamed text delta and return the current healed snapshot."""
        self._chunks.append(delta)
        current = self.buffer
        res = heal_document(
            current,
            self._schema,
            policy=self._policy,
            include_diff=include_diff,
            include_patch=False,
            max_depth=self._max_depth,
            record_metrics=False,
        )
        self._last_snapshot = res
        return StreamSnapshot(
            chunk_count=len(self._chunks),
            total_chars=len(current),
            response=res,
        )

    def finalize(self, *, include_diff: bool = True, include_patch: bool = True) -> HealResponse:
        """Run the final full audit pass with RFC 6902 patch, diff, and metrics enabled."""
        res = heal_document(
            self.buffer,
            self._schema,
            policy=self._policy,
            include_diff=include_diff,
            include_patch=include_patch,
            max_depth=self._max_depth,
            record_metrics=True,
        )
        self._last_snapshot = res
        return res

    def reset(self) -> None:
        self._chunks.clear()
        self._last_snapshot = None
