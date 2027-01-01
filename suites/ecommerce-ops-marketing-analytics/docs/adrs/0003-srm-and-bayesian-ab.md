# ADR 0003: Mandatory SRM Gate Alongside Bayesian A/B Posteriors

## Status
Accepted

## Decision
Always execute a chi-square Sample Ratio Mismatch check (`p < 0.01`) alongside two-proportion z-tests and Beta-Binomial posterior win probabilities so broken traffic splitting is caught before shipping experiment winners.
