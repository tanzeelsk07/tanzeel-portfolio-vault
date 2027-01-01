"""Coding-AI tool-call evaluator computing unbiased pass@k and taxonomy breakdowns."""

from __future__ import annotations

import json
import math
from collections import defaultdict

from ..pipeline import heal_document
from ..schema_healer.validator import validate
from ..schemas import (
    CodingEvalBatchRequest,
    CodingEvalBatchResponse,
    CodingEvalSampleResult,
)
from .presets import get_preset_schema


def unbiased_pass_at_k(n: int, c: int, k: int) -> float:
    """Compute the Codex unbiased pass@k estimator: 1 - C(n-c, k) / C(n, k)."""
    if n <= 0 or k <= 0:
        return 0.0
    if k > n:
        return 1.0 if c > 0 else 0.0
    if n - c < k:
        return 1.0
    return round(1.0 - (math.comb(n - c, k) / math.comb(n, k)), 4)


def evaluate_coding_batch(req: CodingEvalBatchRequest) -> CodingEvalBatchResponse:
    """Score candidate LLM tool-call payloads raw vs healed across pass@k and taxonomy."""
    results: list[CodingEvalSampleResult] = []
    tax_buckets: dict[str, list[tuple[int, int, int]]] = defaultdict(list)

    for sample in req.samples:
        schema = get_preset_schema(sample.preset)
        n = len(sample.candidates)
        raw_ok = 0
        healed_ok = 0
        best_conf = 0.0

        for cand in sample.candidates:
            try:
                raw_obj = json.loads(cand)
                if not validate(raw_obj, schema):
                    raw_ok += 1
            except (json.JSONDecodeError, TypeError):
                pass
            healed = heal_document(cand, schema, policy=sample.policy, include_diff=False, include_patch=False)
            if healed.ok:
                healed_ok += 1
                best_conf = max(best_conf, healed.confidence)

        pk = {f"pass@{k}": unbiased_pass_at_k(n, healed_ok, k) for k in req.k_values}
        results.append(
            CodingEvalSampleResult(
                sample_id=sample.sample_id,
                preset=sample.preset,
                taxonomy=sample.taxonomy,
                n_candidates=n,
                n_valid=healed_ok,
                raw_valid_count=raw_ok,
                best_confidence=round(best_conf, 4),
                pass_at_k=pk,
            )
        )
        tax_buckets[sample.taxonomy].append((n, raw_ok, healed_ok))

    total = max(1, len(results))
    overall_pk = {
        f"pass@{k}": round(sum(r.pass_at_k[f"pass@{k}"] for r in results) / total, 4)
        for k in req.k_values
    }
    raw_pk = {
        f"pass@{k}": round(
            sum(unbiased_pass_at_k(r.n_candidates, r.raw_valid_count, k) for r in results) / total,
            4,
        )
        for k in req.k_values
    }
    breakdown: dict[str, dict[str, float]] = {}
    for tax, entries in sorted(tax_buckets.items()):
        cnt = len(entries)
        raw_rate = sum(unbiased_pass_at_k(n, ro, 1) for n, ro, _ in entries) / cnt
        healed_rate = sum(unbiased_pass_at_k(n, ho, 1) for n, _, ho in entries) / cnt
        breakdown[tax] = {
            "samples": float(cnt),
            "raw_pass_at_1": round(raw_rate, 4),
            "healed_pass_at_1": round(healed_rate, 4),
            "lift": round(healed_rate - raw_rate, 4),
        }

    return CodingEvalBatchResponse(
        total_samples=len(results),
        overall_pass_at_k=overall_pk,
        raw_pass_at_k=raw_pk,
        taxonomy_breakdown=breakdown,
        results=results,
    )
