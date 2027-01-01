"""Pairwise preference ranking with exact zero-sum Elo and Bradley-Terry MLE + 95% confidence intervals."""

from __future__ import annotations

import math
from collections import defaultdict

from ..schemas import LeaderboardEntry, LeaderboardResponse, PairwiseOutcome, PairwiseVoteInput


def update_elo_pair(
    rating_a: float,
    rating_b: float,
    outcome: PairwiseOutcome,
    *,
    k_factor: float = 24.0,
) -> tuple[float, float]:
    """Compute exact zero-sum Elo update for one pairwise match."""
    exp_a = 1.0 / (1.0 + (10.0 ** ((rating_b - rating_a) / 400.0)))
    score_a = 1.0 if outcome == PairwiseOutcome.A else (0.0 if outcome == PairwiseOutcome.B else 0.5)
    delta = k_factor * (score_a - exp_a)
    return rating_a + delta, rating_b - delta


def estimate_bradley_terry(
    models: list[str],
    votes: list[PairwiseVoteInput],
    *,
    max_iter: int = 200,
    tol: float = 1e-7,
    prior: float = 0.05,
) -> tuple[dict[str, float], dict[str, tuple[float, float]]]:
    """Fit Bradley-Terry strengths via MM fixed-point updates with Laplace prior and Wald 95% CIs."""
    if not models:
        return {}, {}
    idx = {m: i for i, m in enumerate(models)}
    n = len(models)
    wins = [0.0] * n
    pair_n = [[0.0] * n for _ in range(n)]

    for v in votes:
        if v.model_a == v.model_b or v.model_a not in idx or v.model_b not in idx:
            continue
        ia, ib = idx[v.model_a], idx[v.model_b]
        w = max(0.1, float(v.confidence))
        pair_n[ia][ib] += w
        pair_n[ib][ia] += w
        if v.outcome == PairwiseOutcome.A:
            wins[ia] += w
        elif v.outcome == PairwiseOutcome.B:
            wins[ib] += w
        else:
            wins[ia] += 0.5 * w
            wins[ib] += 0.5 * w

    # Initialize uniform strengths with symmetric small pseudo-counts to avoid degenerate disconnected graphs.
    strength = [1.0] * n
    for _ in range(max_iter):
        next_s = [1.0] * n
        for i in range(n):
            denom = 0.0
            for j in range(n):
                if i == j:
                    continue
                nij = pair_n[i][j] + prior
                denom += nij / max(1e-12, strength[i] + strength[j])
            next_s[i] = (wins[i] + 0.5 * prior * (n - 1)) / max(1e-12, denom)
        geo_mean = math.exp(sum(math.log(max(1e-12, x)) for x in next_s) / n)
        next_s = [x / geo_mean for x in next_s]
        if max(abs(next_s[i] - strength[i]) for i in range(n)) < tol:
            strength = next_s
            break
        strength = next_s

    # Convert log-strengths to centered Elo-like Bradley-Terry scale + Fisher information SE.
    scale = 400.0 / math.log(10.0)
    log_s = [math.log(max(1e-12, s)) for s in strength]
    bt_scores: dict[str, float] = {}
    ci_bounds: dict[str, tuple[float, float]] = {}

    for i, name in enumerate(models):
        fisher = 0.0
        for j in range(n):
            if i == j:
                continue
            pij = strength[i] / (strength[i] + strength[j])
            fisher += (pair_n[i][j] + prior) * pij * (1.0 - pij)
        se = 1.0 / math.sqrt(max(1e-9, fisher))
        center = 1000.0 + scale * log_s[i]
        half_w = 1.96 * scale * se
        bt_scores[name] = round(center, 2)
        ci_bounds[name] = (round(center - half_w, 2), round(center + half_w, 2))
    return bt_scores, ci_bounds


def rank_pairwise_votes(votes: list[PairwiseVoteInput], *, base_elo: float = 1000.0) -> LeaderboardResponse:
    """Compute Elo + Bradley-Terry leaderboard from pairwise votes."""
    model_set: set[str] = set()
    for v in votes:
        model_set.add(v.model_a)
        model_set.add(v.model_b)
    models = sorted(model_set)

    elo: dict[str, float] = {m: base_elo for m in models}
    matches: dict[str, int] = defaultdict(int)
    wins: dict[str, float] = defaultdict(float)

    for v in votes:
        if v.model_a == v.model_b:
            continue
        elo[v.model_a], elo[v.model_b] = update_elo_pair(elo[v.model_a], elo[v.model_b], v.outcome)
        matches[v.model_a] += 1
        matches[v.model_b] += 1
        if v.outcome == PairwiseOutcome.A:
            wins[v.model_a] += 1.0
        elif v.outcome == PairwiseOutcome.B:
            wins[v.model_b] += 1.0
        else:
            wins[v.model_a] += 0.5
            wins[v.model_b] += 0.5

    bt_scores, bt_cis = estimate_bradley_terry(models, votes)
    entries = [
        LeaderboardEntry(
            model=m,
            elo=round(elo[m], 2),
            bt_score=bt_scores.get(m, base_elo),
            bt_ci_low=bt_cis.get(m, (base_elo, base_elo))[0],
            bt_ci_high=bt_cis.get(m, (base_elo, base_elo))[1],
            matches=matches[m],
            wins=round(wins[m], 2),
            win_rate=round(wins[m] / max(1, matches[m]), 4),
        )
        for m in models
    ]
    entries.sort(key=lambda e: (-e.bt_score, -e.elo, e.model))
    return LeaderboardResponse(total_votes=len(votes), models=entries)
