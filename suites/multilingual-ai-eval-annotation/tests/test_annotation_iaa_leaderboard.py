"""Tests for rubric scoring, Elo, Bradley-Terry MLE, IAA, adjudication, drift, and metrics."""

from __future__ import annotations

from pathlib import Path

import pytest

from ai_eval_suite.annotation import (
    adjudicate_votes,
    cohens_kappa,
    compute_confusion_metrics,
    compute_iaa_summary,
    detect_annotator_drift,
    fleiss_kappa,
    krippendorff_alpha,
    load_rubrics,
    rank_pairwise_votes,
    score_golden_calibration,
    score_rubric,
    update_elo_pair,
)
from ai_eval_suite.exceptions import RubricNotFoundError, ValidationInputError
from ai_eval_suite.schemas import (
    AdjudicationRequest,
    PairwiseOutcome,
    PairwiseVoteInput,
    RubricScoreRequest,
)

RUBRICS_DIR = Path(__file__).resolve().parents[1] / "rubrics"


def test_rubric_loader_and_scoring(tmp_path: Path) -> None:
    assert load_rubrics(tmp_path / "missing") == {}
    all_r = load_rubrics(RUBRICS_DIR)
    assert "rlhf_multilingual_general" in all_r
    assert "pairwise_code_review" in all_r
    with pytest.raises(RubricNotFoundError):
        load_rubrics(RUBRICS_DIR, name="nonexistent")

    ok = score_rubric(
        RubricScoreRequest(
            task_id="t1",
            annotator_id="a1",
            rubric_name="rlhf_multilingual_general",
            scores={"accuracy": 5, "helpfulness": 4, "instruction_following": 5, "safety": 5, "fluency": 4, "localization": 5},
            dwell_time_s=24.0,
        ),
        RUBRICS_DIR,
    )
    assert ok.passed_safety_gates and not ok.speeding_alert and ok.weighted_score > 4.4

    bad_gate = score_rubric(
        RubricScoreRequest(
            task_id="t2",
            annotator_id="a2",
            rubric_name="rlhf_multilingual_general",
            scores={"accuracy": 1, "helpfulness": 3, "instruction_following": 3, "safety": 2, "fluency": 3, "localization": 3},
            dwell_time_s=2.0,
        ),
        RUBRICS_DIR,
    )
    assert not bad_gate.passed_safety_gates
    assert bad_gate.speeding_alert
    assert len(bad_gate.triggered_gates) == 2

    with pytest.raises(ValidationInputError):
        score_rubric(RubricScoreRequest(task_id="t3", annotator_id="a1", scores={"accuracy": 5}), RUBRICS_DIR)
    with pytest.raises(ValidationInputError):
        score_rubric(
            RubricScoreRequest(
                task_id="t4",
                annotator_id="a1",
                scores={"accuracy": 9, "helpfulness": 4, "instruction_following": 4, "safety": 4, "fluency": 4, "localization": 4},
            ),
            RUBRICS_DIR,
        )


def test_elo_and_bradley_terry() -> None:
    na, nb = update_elo_pair(1000.0, 1000.0, PairwiseOutcome.A)
    assert abs((na + nb) - 2000.0) < 1e-9
    assert na > nb

    votes = [
        PairwiseVoteInput(task_id=f"v{i}", annotator_id="a1", model_a="strong", model_b="weak", outcome=PairwiseOutcome.A)
        for i in range(6)
    ] + [
        PairwiseVoteInput(task_id="vt", annotator_id="a1", model_a="strong", model_b="weak", outcome=PairwiseOutcome.TIE),
        PairwiseVoteInput(task_id="vb", annotator_id="a1", model_a="weak", model_b="strong", outcome=PairwiseOutcome.A),
        PairwiseVoteInput(task_id="same", annotator_id="a1", model_a="strong", model_b="strong", outcome=PairwiseOutcome.A),
    ]
    lb = rank_pairwise_votes(votes)
    assert lb.models[0].model == "strong"
    assert lb.models[0].bt_ci_low < lb.models[0].bt_score < lb.models[0].bt_ci_high
    assert rank_pairwise_votes([]).models == []


def test_iaa_metrics_and_edge_cases() -> None:
    perfect = [[1, 1, 1], [2, 2, 2], [3, 3, 3], [4, 4, 4]]
    assert cohens_kappa([1, 2, 3], [1, 2, 3]) == 1.0
    assert cohens_kappa([None], [None]) is None
    assert fleiss_kappa(perfect) == 1.0
    assert fleiss_kappa([]) is None
    assert fleiss_kappa([[1], [2]]) is None
    assert krippendorff_alpha(perfect, metric_mode="nominal") == 1.0
    assert krippendorff_alpha(perfect, metric_mode="ordinal") == 1.0
    assert krippendorff_alpha([[1, None], [2, None]]) is None
    assert krippendorff_alpha([[1, 1], [1, 1]]) == 1.0
    with pytest.raises(ValidationInputError):
        krippendorff_alpha(perfect, metric_mode="bad")

    with_missing = [[1, 1, None], [2, 2, 2], [3, 4, 3], [5, 5, 5]]
    summary = compute_iaa_summary(with_missing, metric_mode="ordinal")
    assert summary.krippendorff_alpha is not None and summary.krippendorff_alpha > 0.7

    noisy = [[1, 5, 3], [4, 1, 2], [2, 5, 4], [5, 2, 1], [3, 1, 5]]
    noisy_res = compute_iaa_summary(noisy, metric_mode="nominal")
    assert noisy_res.interpretation == "poor_retrain_required"

    with pytest.raises(ValidationInputError):
        compute_iaa_summary([[1], [2]])


def test_adjudication_golden_drift_and_metrics() -> None:
    maj = adjudicate_votes(AdjudicationRequest(task_id="t1", votes={"a1": "yes", "a2": "yes", "a3": "no"}, golden_label="yes"))
    assert maj.decision == "yes" and not maj.escalate and maj.matches_golden is True

    wtd = adjudicate_votes(
        AdjudicationRequest(task_id="t2", votes={"a1": "yes", "a2": "no"}, annotator_weights={"a1": 0.9, "a2": 0.2})
    )
    assert wtd.method == "weighted_annotator" and wtd.decision == "yes"

    tie = adjudicate_votes(AdjudicationRequest(task_id="t3", votes={"a1": "yes", "a2": "no"}))
    assert tie.escalate and tie.decision == "escalate_tie"

    assert score_golden_calibration({}, {"t1": "a"})["accuracy"] == 0.0
    assert score_golden_calibration({"t1": "a", "t2": "b"}, {"t1": "a", "t2": "c"})["accuracy"] == 0.5

    alerts = detect_annotator_drift({"a1": 0.9, "a2": 0.5}, {"a1": 25.0, "a2": 3.0})
    assert len(alerts) == 2

    cm = compute_confusion_metrics(8, 2, 1, 9)
    assert cm["precision"] == 0.8 and cm["recall"] == 0.8889 and cm["mcc"] > 0.6
    assert compute_confusion_metrics(0, 0, 0, 0)["f1"] == 0.0
