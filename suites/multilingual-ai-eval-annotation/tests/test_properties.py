"""Hypothesis property tests for IAA invariants, Elo zero-sum symmetry, and Devanagari normalization."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from ai_eval_suite.annotation import fleiss_kappa, krippendorff_alpha, update_elo_pair
from ai_eval_suite.multilingual import normalize_text
from ai_eval_suite.schemas import PairwiseOutcome


@given(
    labels=st.lists(st.integers(min_value=1, max_value=5), min_size=3, max_size=20),
    n_raters=st.integers(min_value=2, max_value=5),
)
@settings(max_examples=80, deadline=None)
def test_iaa_perfect_agreement_is_one(labels: list[int], n_raters: int) -> None:
    matrix = [[lbl] * n_raters for lbl in labels]
    assert fleiss_kappa(matrix) == 1.0
    assert krippendorff_alpha(matrix, metric_mode="nominal") == 1.0
    assert krippendorff_alpha(matrix, metric_mode="ordinal") == 1.0


@given(
    matrix=st.lists(
        st.lists(st.integers(min_value=1, max_value=4), min_size=3, max_size=3),
        min_size=4,
        max_size=12,
    )
)
@settings(max_examples=80, deadline=None)
def test_iaa_rater_permutation_invariance(matrix: list[list[int]]) -> None:
    reversed_raters = [list(reversed(row)) for row in matrix]
    assert krippendorff_alpha(matrix, metric_mode="nominal") == krippendorff_alpha(reversed_raters, metric_mode="nominal")
    assert fleiss_kappa(matrix) == fleiss_kappa(reversed_raters)


@given(
    ra=st.floats(min_value=200.0, max_value=2400.0),
    rb=st.floats(min_value=200.0, max_value=2400.0),
    outcome=st.sampled_from([PairwiseOutcome.A, PairwiseOutcome.B, PairwiseOutcome.TIE]),
)
@settings(max_examples=100, deadline=None)
def test_elo_zero_sum_symmetry(ra: float, rb: float, outcome: PairwiseOutcome) -> None:
    na, nb = update_elo_pair(ra, rb, outcome)
    assert abs((na + nb) - (ra + rb)) < 1e-8


@given(txt=st.text(min_size=0, max_size=120))
@settings(max_examples=100, deadline=None)
def test_unicode_normalization_idempotent(txt: str) -> None:
    once, _, _ = normalize_text(txt)
    twice, zw2, folded2 = normalize_text(once)
    assert once == twice
    assert zw2 == 0
    assert folded2 == 0
