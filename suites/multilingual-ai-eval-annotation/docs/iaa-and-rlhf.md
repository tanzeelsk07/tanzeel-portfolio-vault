# IAA & RLHF Statistical Reference

## Inter-Annotator Agreement

- **Cohen's Kappa (`κ`):** Exact chance-corrected pairwise agreement between two raters; the suite reports the mean across all rater pairs with non-empty overlap.
- **Fleiss' Kappa (`κ`):** Multi-rater generalization for complete equal-rater item rows.
- **Krippendorff's Alpha (`α`):** Coincidence-matrix formulation supporting arbitrary missing ratings (`None`) with both `nominal` (`δ² = 1` for mismatches) and `ordinal` (`δ² = (∑ n_g - (n_lo + n_hi)/2)²`) distance metrics.

## Pairwise Ranking

- **Elo:** Exact zero-sum logistic update (`K = 24`, base `1000`).
- **Bradley-Terry MLE:** Iterative MM fixed-point solver with symmetric Laplace prior (`0.05`) to guarantee convergence on sparse or disconnected match graphs, mapped to centered `1000 + (400 / ln 10) * log(s_i)` with Wald 95% confidence intervals from Fisher information.
