# ADR 0001: Bradley-Terry MM Solver with Laplace Prior

## Status
Accepted

## Decision
Estimate Bradley-Terry pairwise strengths via Minorization-Maximization (MM) fixed-point updates regularized with a symmetric `0.05` Laplace prior per pair, scaled onto Elo-comparable coordinates (`1000 + 400/ln(10) * log(s_i)`) with Wald 95% confidence intervals derived from Fisher information.

## Consequences
Converges reliably even on sparse or disconnected model graphs while reporting uncertainty transparently alongside zero-sum sequential Elo.
