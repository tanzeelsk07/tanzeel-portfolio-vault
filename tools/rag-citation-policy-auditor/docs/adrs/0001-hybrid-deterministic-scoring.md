# ADR 0001: Hybrid Deterministic Scoring with Pluggable Dense Embedder

- **Status:** Accepted
- **Date:** 2026-10-02

## Decision
Rank source clauses with a weighted deterministic hybrid of lexical overlap (`0.35`), bag-of-tokens cosine (`0.25`), character 4-gram Jaccard (`0.20`), hashing-embedder cosine (`0.10`), and normalized Okapi BM25 (`0.10`), behind a `DenseEmbedder` protocol.

## Consequences
Zero network latency or GPU requirements for CI/offline audits (`p50 = 13.7 ms`, `0.29 MB` RAM). Trade-off: low-overlap semantic paraphrases produce honest false positives (`77.1%` on `grounded_paraphrase`) until a neural embedder is plugged in.
