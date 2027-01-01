"""Pure-Python Inter-Annotator Agreement: Cohen's Kappa, Fleiss' Kappa, and Krippendorff's Alpha."""

from __future__ import annotations

from collections import Counter

from ..exceptions import ValidationInputError
from ..schemas import IaaResponse

RatingValue = int | str | None


def cohens_kappa(rater_a: list[RatingValue], rater_b: list[RatingValue]) -> float | None:
    """Compute unweighted Cohen's Kappa over co-rated items."""
    pairs = [(a, b) for a, b in zip(rater_a, rater_b, strict=True) if a is not None and b is not None]
    n = len(pairs)
    if n == 0:
        return None
    observed = sum(1 for a, b in pairs if a == b) / n
    ca = Counter(a for a, _ in pairs)
    cb = Counter(b for _, b in pairs)
    cats = set(ca) | set(cb)
    expected = sum((ca[c] / n) * (cb[c] / n) for c in cats)
    if abs(1.0 - expected) < 1e-12:
        return 1.0 if abs(observed - 1.0) < 1e-12 else 0.0
    return round((observed - expected) / (1.0 - expected), 4)


def fleiss_kappa(
    matrix: list[list[RatingValue]],
    categories: list[int | str] | None = None,
) -> float | None:
    """Compute Fleiss' Kappa for complete rows with equal rater counts (>=2)."""
    complete_rows = [[v for v in row if v is not None] for row in matrix]
    if not complete_rows:
        return None
    n_raters = len(complete_rows[0])
    if n_raters < 2 or any(len(r) != n_raters for r in complete_rows):
        return None

    cats = list(categories) if categories is not None else sorted({v for r in complete_rows for v in r}, key=str)
    if not cats:
        return None
    n_items = len(complete_rows)
    total_ratings = n_items * n_raters
    cat_counts: dict[int | str, int] = {c: 0 for c in cats}
    p_i_sum = 0.0

    for row in complete_rows:
        cnt = Counter(row)
        for c in cats:
            cat_counts[c] += cnt[c]
        p_i = (sum(cnt[c] * (cnt[c] - 1) for c in cats)) / (n_raters * (n_raters - 1))
        p_i_sum += p_i

    p_bar = p_i_sum / n_items
    p_e = sum((cat_counts[c] / total_ratings) ** 2 for c in cats)
    if abs(1.0 - p_e) < 1e-12:
        return 1.0 if abs(p_bar - 1.0) < 1e-12 else 0.0
    return round((p_bar - p_e) / (1.0 - p_e), 4)


def _ordinal_delta_sq(
    rank_idx_a: int,
    rank_idx_b: int,
    marginal: list[float],
) -> float:
    if rank_idx_a == rank_idx_b:
        return 0.0
    lo, hi = min(rank_idx_a, rank_idx_b), max(rank_idx_a, rank_idx_b)
    # Krippendorff ordinal distance: (sum_{g=lo}^{hi} n_g - (n_lo + n_hi)/2)^2
    total = sum(marginal[lo : hi + 1]) - 0.5 * (marginal[lo] + marginal[hi])
    return total * total


def krippendorff_alpha(
    matrix: list[list[RatingValue]],
    *,
    metric_mode: str = "nominal",
    categories: list[int | str] | None = None,
) -> float | None:
    """Compute Krippendorff's Alpha supporting missing values, nominal, and ordinal metrics."""
    if metric_mode not in ("nominal", "ordinal"):
        raise ValidationInputError(f"Unsupported metric_mode {metric_mode!r}; expected 'nominal' or 'ordinal'.")

    cleaned = [[v for v in row if v is not None] for row in matrix]
    usable = [row for row in cleaned if len(row) >= 2]
    if not usable:
        return None

    observed_cats: list[int | str] = (
        list(categories)
        if categories is not None
        else sorted({v for row in usable for v in row}, key=lambda x: (isinstance(x, str), x))
    )
    if len(observed_cats) <= 1:
        return 1.0

    cat_to_idx = {c: i for i, c in enumerate(observed_cats)}
    k = len(observed_cats)
    coinc = [[0.0] * k for _ in range(k)]

    for row in usable:
        m_u = len(row)
        denom = float(m_u - 1)
        counts = Counter(row)
        for ca, na in counts.items():
            ia = cat_to_idx[ca]
            for cb, nb in counts.items():
                ib = cat_to_idx[cb]
                if ia == ib:
                    coinc[ia][ib] += (na * (na - 1)) / denom
                else:
                    coinc[ia][ib] += (na * nb) / denom

    marginal = [sum(coinc[i]) for i in range(k)]
    n_total = sum(marginal)
    if n_total <= 1.0:
        return None

    def dist_sq(i: int, j: int) -> float:
        if i == j:
            return 0.0
        if metric_mode == "nominal":
            return 1.0
        return _ordinal_delta_sq(i, j, marginal)

    d_obs = 0.0
    d_exp = 0.0
    for i in range(k):
        for j in range(i + 1, k):
            d = dist_sq(i, j)
            d_obs += coinc[i][j] * d
            d_exp += marginal[i] * marginal[j] * d

    if d_exp <= 1e-12:
        return 1.0 if d_obs <= 1e-12 else 0.0
    alpha = 1.0 - ((n_total - 1.0) * d_obs / d_exp)
    return round(alpha, 4)


def _interpret_iaa(val: float | None) -> str:
    if val is None:
        return "insufficient_data"
    if val >= 0.80:
        return "almost_perfect"
    if val >= 0.67:
        return "tentative_reliable"
    if val >= 0.40:
        return "moderate"
    if val >= 0.20:
        return "fair"
    return "poor_retrain_required"


def compute_iaa_summary(
    matrix: list[list[RatingValue]],
    *,
    metric_mode: str = "nominal",
    categories: list[int | str] | None = None,
) -> IaaResponse:
    """Compute pairwise-mean Cohen's Kappa, Fleiss' Kappa, and Krippendorff's Alpha together."""
    if not matrix or any(not row for row in matrix):
        raise ValidationInputError("ratings_matrix must contain non-empty item rows.")
    n_raters = max(len(r) for r in matrix)
    if n_raters < 2:
        raise ValidationInputError("At least 2 raters are required for IAA.")

    padded = [list(r) + [None] * (n_raters - len(r)) for r in matrix]
    cohen_vals: list[float] = []
    for i in range(n_raters):
        col_i = [row[i] for row in padded]
        for j in range(i + 1, n_raters):
            col_j = [row[j] for row in padded]
            k = cohens_kappa(col_i, col_j)
            if k is not None:
                cohen_vals.append(k)

    cohen_mean = round(sum(cohen_vals) / len(cohen_vals), 4) if cohen_vals else None
    fleiss = fleiss_kappa(padded, categories=categories)
    alpha = krippendorff_alpha(padded, metric_mode=metric_mode, categories=categories)
    primary = alpha if alpha is not None else (fleiss if fleiss is not None else cohen_mean)
    return IaaResponse(
        items=len(matrix),
        raters=n_raters,
        cohens_kappa_pairwise_mean=cohen_mean,
        fleiss_kappa=fleiss,
        krippendorff_alpha=alpha,
        metric_mode=metric_mode,
        interpretation=_interpret_iaa(primary),
    )
