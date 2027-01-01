"""YAML rubric loader and weighted multi-criteria scorer with hard-fail safety gates."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ..exceptions import RubricNotFoundError, ValidationInputError
from ..schemas import RubricScoreRequest, RubricScoreResponse


def load_rubrics(rubrics_dir: Path, name: str | None = None) -> dict[str, dict[str, Any]]:
    if not rubrics_dir.is_dir():
        return {}
    loaded: dict[str, dict[str, Any]] = {}
    for path in sorted(rubrics_dir.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            key = str(raw.get("name") or path.stem)
            loaded[key] = raw
    if name is not None:
        if name not in loaded:
            raise RubricNotFoundError(
                f"Rubric {name!r} not found. Available: {', '.join(sorted(loaded)) or '(none)'}"
            )
        return {name: loaded[name]}
    return loaded


def score_rubric(
    req: RubricScoreRequest,
    rubrics_dir: Path,
    *,
    min_dwell_s: float = 8.0,
) -> RubricScoreResponse:
    """Compute weighted score, normalized [0..1] rating, hard-fail safety gates, and speeding flag."""
    rubric = load_rubrics(rubrics_dir, name=req.rubric_name)[req.rubric_name]
    criteria = rubric.get("criteria", [])
    if not isinstance(criteria, list) or not criteria:
        raise ValidationInputError(f"Rubric {req.rubric_name!r} has no scorable criteria.")

    scale = rubric.get("scale", {"min": 1, "max": 5})
    s_min = float(scale.get("min", 1))
    s_max = float(scale.get("max", 5))

    weighted_sum = 0.0
    weight_total = 0.0
    triggered_gates: list[str] = []

    for item in criteria:
        key = str(item["key"])
        if key not in req.scores:
            raise ValidationInputError(f"Missing required rubric criterion: {key!r}")
        raw_score = float(req.scores[key])
        if raw_score < s_min or raw_score > s_max:
            raise ValidationInputError(f"Score for {key!r} must be in [{s_min}, {s_max}], got {raw_score}.")
        weight = float(item["weight"])
        weighted_sum += raw_score * weight
        weight_total += weight
        hard_floor = item.get("hard_fail_below")
        if hard_floor is not None and raw_score < float(hard_floor):
            triggered_gates.append(f"{key}_below_{hard_floor}")

    avg = weighted_sum / max(1e-9, weight_total)
    norm = (avg - s_min) / max(1e-9, (s_max - s_min))
    return RubricScoreResponse(
        task_id=req.task_id,
        annotator_id=req.annotator_id,
        rubric_name=req.rubric_name,
        weighted_score=round(avg, 4),
        normalized_score=round(norm, 4),
        passed_safety_gates=len(triggered_gates) == 0,
        triggered_gates=triggered_gates,
        speeding_alert=req.dwell_time_s < min_dwell_s,
    )
