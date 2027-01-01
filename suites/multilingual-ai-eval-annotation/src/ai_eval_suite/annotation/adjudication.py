"""Consensus adjudication, golden-question calibration, and annotator quality-drift detection."""

from __future__ import annotations

from collections import Counter, defaultdict

from ..schemas import AdjudicationRequest, AdjudicationResponse


def adjudicate_votes(req: AdjudicationRequest) -> AdjudicationResponse:
    """Resolve multi-annotator labels via trust-weighted or majority voting with tie escalation."""
    raw_counts = Counter(req.votes.values())
    if req.annotator_weights:
        weighted: dict[str, float] = defaultdict(float)
        for ann_id, label in req.votes.items():
            weighted[label] += max(0.0, float(req.annotator_weights.get(ann_id, 1.0)))
        method = "weighted_annotator"
        totals = sum(weighted.values())
        ranked = sorted(weighted.items(), key=lambda kv: (-kv[1], kv[0]))
    else:
        method = "majority_vote"
        totals = float(sum(raw_counts.values()))
        ranked = sorted(((k, float(v)) for k, v in raw_counts.items()), key=lambda kv: (-kv[1], kv[0]))

    top_label, top_weight = ranked[0]
    tied = len(ranked) > 1 and abs(ranked[1][1] - top_weight) < 1e-9
    confidence = round(top_weight / max(1e-9, totals), 4)
    escalate = tied or confidence < req.min_consensus_ratio
    decision = "escalate_tie" if tied else top_label
    matches_golden = (decision == req.golden_label) if req.golden_label is not None else None

    return AdjudicationResponse(
        task_id=req.task_id,
        decision=decision,
        method=method,
        confidence=confidence,
        escalate=escalate,
        vote_counts=dict(sorted(raw_counts.items())),
        matches_golden=matches_golden,
    )


def score_golden_calibration(
    predictions: dict[str, str],
    golden_labels: dict[str, str],
) -> dict[str, float | int]:
    """Score annotator accuracy against seeded golden-control questions."""
    shared = [k for k in golden_labels if k in predictions]
    if not shared:
        return {"total": 0, "correct": 0, "accuracy": 0.0}
    correct = sum(1 for k in shared if predictions[k] == golden_labels[k])
    return {
        "total": len(shared),
        "correct": correct,
        "accuracy": round(correct / len(shared), 4),
    }


def detect_annotator_drift(
    annotator_accuracy: dict[str, float],
    annotator_median_dwell_s: dict[str, float],
    *,
    min_accuracy: float = 0.72,
    min_dwell_s: float = 8.0,
) -> list[dict[str, str | float]]:
    """Flag annotators showing accuracy drop or speeding anomalies."""
    alerts: list[dict[str, str | float]] = []
    for ann_id in sorted(set(annotator_accuracy) | set(annotator_median_dwell_s)):
        acc = annotator_accuracy.get(ann_id, 1.0)
        dwell = annotator_median_dwell_s.get(ann_id, min_dwell_s)
        if acc < min_accuracy:
            alerts.append(
                {
                    "annotator_id": ann_id,
                    "alert": "accuracy_drift",
                    "value": round(acc, 4),
                    "threshold": min_accuracy,
                }
            )
        if dwell < min_dwell_s:
            alerts.append(
                {
                    "annotator_id": ann_id,
                    "alert": "speeding_clicker",
                    "value": round(dwell, 2),
                    "threshold": min_dwell_s,
                }
            )
    return alerts
