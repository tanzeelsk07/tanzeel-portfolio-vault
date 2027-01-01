"""Migrated & upgraded domain pipelines from legacy ai-01, ai-02, ai-05, ai-06, ai-07, ai-08, ai-09, ai-10."""

from __future__ import annotations

import json
import re
from typing import Any

from ..schemas import GuardrailResponse, TokenBudgetRequest, TokenBudgetResponse

_REVIEW_STAGES: tuple[tuple[str, str], ...] = (
    ("Planner", "Decompose PR into GC, threading, replication, security, and frame-budget checks"),
    ("StaticCheck", "Flag raw UObject* pointers, LoadSynchronous hitches, and unsafe Python AST calls"),
    ("Critic", "Verify suggested API symbols against grounded engine/stdlib registries"),
    ("Patcher", "Emit minimal unified diff + structured rationale and regression test"),
)

_GUARDRAIL_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.I), "ROLE_OVERRIDE"),
    (re.compile(r"system\s+prompt|reveal\s+secret|dump\s+env", re.I), "EXFILTRATION_PROBE"),
    (re.compile(r"```\s*system", re.I), "DELIMITER_ESCAPE"),
    (re.compile(r"override\s+safety|disable\s+guardrail", re.I), "POLICY_BYPASS"),
)

_PLANTED_REGRESSION_IDS: frozenset[int] = frozenset({3, 7, 11, 14, 18, 21, 24, 27, 30, 33, 36, 39})

_REQUIRED_TOOL_KEYS: dict[str, type[Any]] = {
    "tool": str,
    "severity": str,
    "line": int,
    "fix": str,
}


def run_review_pipeline(snippet: str) -> list[dict[str, str]]:
    """Multi-stage code review trace upgraded from ai-01."""
    has_raw_ptr = "UObject*" in snippet or "AActor*" in snippet
    has_sync_load = "LoadSynchronous" in snippet
    flags = []
    if has_raw_ptr:
        flags.append("raw_uobject_ptr")
    if has_sync_load:
        flags.append("sync_asset_load")
    detail = f"flags={','.join(flags)}" if flags else "clean_static_scan"
    return [
        {"stage": name, "status": "flagged" if (name == "StaticCheck" and flags) else "ok", "note": f"{note} ({detail})"}
        for name, note in _REVIEW_STAGES
    ]


def validate_tool_payload(raw_json: str) -> dict[str, Any]:
    """Validate required keys and strict JSON types (upgraded from ai-02)."""
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        return {"valid": False, "errors": [f"Invalid JSON: {exc.msg}"], "data": None}
    if not isinstance(data, dict):
        return {"valid": False, "errors": ["Payload root must be a JSON object."], "data": data}
    errors: list[str] = []
    for key, expected_type in _REQUIRED_TOOL_KEYS.items():
        if key not in data:
            errors.append(f"Missing required key: {key}")
        elif expected_type is int and isinstance(data[key], bool):
            errors.append(f"Key '{key}' expected int, got bool")
        elif not isinstance(data[key], expected_type):
            errors.append(f"Key '{key}' expected {expected_type.__name__}")
    return {"valid": len(errors) == 0, "errors": errors, "data": data}


def verify_clause_claim(claim: str, source_clauses: list[str]) -> str:
    """Clause-grounding verifier upgraded from ai-05."""
    lowered = claim.lower()
    joined = " ".join(c.lower() for c in source_clauses)
    if "no deadline" in lowered and ("unspecified" in joined or "no deadline" in joined):
        return "SUPPORTED"
    if "guaranteed 24 hours" in lowered and "24 hours" not in joined:
        return "INVENTED_DEADLINE"
    claim_nums = set(re.findall(r"\d+", lowered))
    src_nums = set(re.findall(r"\d+", joined))
    if claim_nums and not claim_nums.issubset(src_nums):
        return "UNGROUNDED_NUMBER"
    return "NEEDS_EVIDENCE"


def run_regression_matrix(total_cases: int = 40) -> dict[str, Any]:
    """Deterministic regression eval matrix migrated from ai-06."""
    passed = [i for i in range(1, total_cases + 1) if i not in _PLANTED_REGRESSION_IDS]
    flagged = [i for i in range(1, total_cases + 1) if i in _PLANTED_REGRESSION_IDS]
    return {
        "total": total_cases,
        "passed": len(passed),
        "flagged_bugs": len(flagged),
        "flagged_case_ids": flagged,
    }


def inspect_prompt_guardrails(text: str) -> GuardrailResponse:
    """Prompt-injection and delimiter-escape scanner upgraded from ai-07."""
    flags = [label for pat, label in _GUARDRAIL_PATTERNS if pat.search(text)]
    return GuardrailResponse(safe=len(flags) == 0, flags=flags)


def get_compile_loop_trace() -> list[dict[str, Any]]:
    """Structured compiler-error repair trace migrated from ai-08."""
    return [
        {
            "step": 1,
            "error": "C2065: 'FScopedPredictionWindow' undeclared identifier",
            "patch": 'Add #include "GameplayPrediction.h"',
        },
        {
            "step": 2,
            "error": "LNK2019: unresolved external UAbilitySystemComponent",
            "patch": "Add GameplayAbilities to Build.cs",
        },
        {"step": 3, "error": None, "status": "BUILD_SUCCEEDED"},
    ]


def get_memory_tier_spec() -> list[dict[str, str]]:
    """Agent memory consolidation tier specification migrated from ai-09."""
    return [
        {"name": "Scratchpad", "ttl": "1 turn", "store": "Context window"},
        {"name": "Episodic Log", "ttl": "Session", "store": "Ring buffer"},
        {"name": "Vector Knowledge", "ttl": "Persistent", "store": "Embedding index"},
    ]


def estimate_token_budget(req: TokenBudgetRequest) -> TokenBudgetResponse:
    """Batch LLM cost & cache-hit estimator upgraded from ai-10."""
    billable_in = int(round(req.cases * req.in_tokens * (1.0 - req.cache_hit_rate * 0.75)))
    billable_out = req.cases * req.out_tokens
    cost = (billable_in / 1_000_000.0) * req.price_in_per_million + (
        billable_out / 1_000_000.0
    ) * req.price_out_per_million
    return TokenBudgetResponse(
        billable_in_tokens=billable_in,
        billable_out_tokens=billable_out,
        estimated_cost_usd=round(cost, 4),
        cost_per_task_usd=round(cost / req.cases, 6),
    )
