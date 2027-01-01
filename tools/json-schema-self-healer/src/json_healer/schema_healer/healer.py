"""Schema-guided structural healer: coercion, fuzzy enum recovery, typo relocation, defaults, and anyOf/oneOf."""

from __future__ import annotations

import copy
from typing import Any

from ..schemas import HealingPolicy, RepairStepSchema
from .refs import dereference
from .validator import validate


def _edit_distance(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + (0 if ca == cb else 1)))
        prev = curr
    return prev[-1]


def _closest_match(value: str, candidates: list[str], *, max_dist_ratio: float = 0.45) -> tuple[str | None, float]:
    vl = value.strip().lower()
    best: str | None = None
    best_dist = 999
    for cand in candidates:
        cl = cand.lower()
        if vl == cl:
            return cand, 0.97
        d = _edit_distance(vl, cl)
        if d < best_dist:
            best_dist = d
            best = cand
    if best is None:
        return None, 0.0
    max_len = max(len(vl), len(best), 1)
    if best_dist / max_len <= max_dist_ratio:
        return best, round(max(0.55, 1.0 - (best_dist / max_len)), 2)
    return None, 0.0


def _coerce_value(val: Any, target_type: str, path: str, steps: list[RepairStepSchema]) -> Any:
    if target_type == "integer" and not isinstance(val, bool):
        if isinstance(val, float) and val.is_integer():
            steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="coerce_int", path=path, message=f"Coerced float {val} -> int {int(val)}", confidence=0.92))
            return int(val)
        if isinstance(val, str):
            try:
                num = float(val.strip().replace(",", ""))
                if num.is_integer():
                    steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="coerce_int", path=path, message=f"Coerced string {val!r} -> int {int(num)}", confidence=0.88))
                    return int(num)
            except ValueError:
                pass
    elif target_type == "number" and isinstance(val, str):
        try:
            num = float(val.strip().replace(",", ""))
            steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="coerce_number", path=path, message=f"Coerced string {val!r} -> float {num}", confidence=0.88))
            return num
        except ValueError:
            pass
    elif target_type == "boolean":
        if isinstance(val, str):
            low = val.strip().lower()
            if low in {"true", "yes", "1", "on"}:
                steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="coerce_bool", path=path, message=f"Coerced {val!r} -> true", confidence=0.87))
                return True
            if low in {"false", "no", "0", "off"}:
                steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="coerce_bool", path=path, message=f"Coerced {val!r} -> false", confidence=0.87))
                return False
        elif isinstance(val, int) and val in (0, 1) and not isinstance(val, bool):
            steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="coerce_bool", path=path, message=f"Coerced {val} -> {bool(val)}", confidence=0.84))
            return bool(val)
    elif target_type == "string" and isinstance(val, (int, float, bool)) and not isinstance(val, dict):
        steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="coerce_string", path=path, message=f"Coerced {type(val).__name__} {val!r} -> string", confidence=0.85))
        return str(val).lower() if isinstance(val, bool) else str(val)
    elif target_type == "array" and not isinstance(val, (list, dict)) and val is not None:
        steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="wrap_array", path=path, message=f"Wrapped scalar {type(val).__name__} into single-item array", confidence=0.72))
        return [val]
    return val


def heal_against_schema(
    data: Any,
    schema: dict[str, Any],
    *,
    policy: HealingPolicy = HealingPolicy.STRICT,
    path: str = "$",
    root_schema: dict[str, Any] | None = None,
) -> tuple[Any, list[RepairStepSchema]]:
    """Apply policy-aware structural healing guided by a Draft 2020-12 JSON Schema."""
    if policy == HealingPolicy.STRICT:
        return copy.deepcopy(data), []

    root = root_schema if root_schema is not None else schema
    sch = dereference(schema, root)
    steps: list[RepairStepSchema] = []
    cur = copy.deepcopy(data)

    # Branch selection for anyOf / oneOf
    for kw in ("oneOf", "anyOf"):
        if kw in sch and isinstance(sch[kw], list) and sch[kw]:
            # If already valid against one branch, leave untouched
            if any(len(validate(cur, b, path, root_schema=root)) == 0 for b in sch[kw]):
                break
            best_val = cur
            best_steps: list[RepairStepSchema] = []
            best_errs = 999
            for branch in sch[kw]:
                cand_val, cand_steps = heal_against_schema(cur, branch, policy=policy, path=path, root_schema=root)
                errs_n = len(validate(cand_val, branch, path, root_schema=root))
                if errs_n < best_errs:
                    best_errs = errs_n
                    best_val = cand_val
                    best_steps = cand_steps
            steps.extend(best_steps)
            cur = best_val
            if best_errs == 0 and "properties" not in sch:
                return cur, steps

    # Type coercion
    exp_type = sch.get("type")
    target_type = exp_type if isinstance(exp_type, str) else (exp_type[0] if isinstance(exp_type, list) and exp_type else None)
    if target_type:
        cur = _coerce_value(cur, target_type, path, steps)

    # Fuzzy enum recovery
    if "enum" in sch and cur not in sch["enum"] and isinstance(cur, str):
        str_cands = [str(x) for x in sch["enum"] if isinstance(x, str)]
        matched, conf = _closest_match(cur, str_cands)
        if matched is not None:
            steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="fuzzy_enum", path=path, message=f"Mapped enum {cur!r} -> {matched!r}", confidence=conf))
            cur = matched

    # Object field-name typo relocation, default injection, additionalProperties pruning
    if isinstance(cur, dict):
        props: dict[str, Any] = sch.get("properties", {})
        if props:
            unknown_keys = [k for k in list(cur.keys()) if k not in props]
            missing_keys = [k for k in props if k not in cur]
            for uk in unknown_keys:
                if not missing_keys:
                    break
                match_k, conf = _closest_match(uk, missing_keys, max_dist_ratio=0.45)
                if match_k is not None:
                    cur[match_k] = cur.pop(uk)
                    missing_keys.remove(match_k)
                    steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="rename_typo_key", path=f"{path}.{match_k}", message=f"Relocated typo key {uk!r} -> {match_k!r}", confidence=conf))

            # Inject explicit schema defaults for missing required fields
            for req in sch.get("required", []):
                if req not in cur and req in props:
                    psch = dereference(props[req], root)
                    if "default" in psch:
                        cur[req] = copy.deepcopy(psch["default"])
                        steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="inject_default", path=f"{path}.{req}", message=f"Injected schema default for missing required key {req!r}", confidence=0.78))

            # Prune unexpected keys when additionalProperties is False
            if sch.get("additionalProperties") is False:
                for extra_k in [k for k in list(cur.keys()) if k not in props]:
                    cur.pop(extra_k)
                    steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="prune_additional_key", path=f"{path}.{extra_k}", message=f"Removed disallowed additional key {extra_k!r}", confidence=0.80))

            for k, psub in props.items():
                if k in cur:
                    new_v, sub_steps = heal_against_schema(cur[k], psub, policy=policy, path=f"{path}.{k}", root_schema=root)
                    cur[k] = new_v
                    steps.extend(sub_steps)

    # Array item healing & unique deduplication
    if isinstance(cur, list):
        if "items" in sch and isinstance(sch["items"], dict):
            healed_items: list[Any] = []
            for idx, item in enumerate(cur):
                hv, sub_steps = heal_against_schema(item, sch["items"], policy=policy, path=f"{path}[{idx}]", root_schema=root)
                healed_items.append(hv)
                steps.extend(sub_steps)
            cur = healed_items
        if sch.get("uniqueItems"):
            seen: set[str] = set()
            deduped: list[Any] = []
            removed = 0
            for item in cur:
                key = str(item)
                if key not in seen:
                    seen.add(key)
                    deduped.append(item)
                else:
                    removed += 1
            if removed:
                steps.append(RepairStepSchema(step=0, stage="schema_healer", kind="dedupe_array", path=path, message=f"Removed {removed} duplicate array item(s)", confidence=0.86))
                cur = deduped

    return cur, steps
