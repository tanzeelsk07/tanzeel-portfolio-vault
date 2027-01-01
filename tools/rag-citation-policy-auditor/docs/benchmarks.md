# Multilingual Benchmark Methodology & Results

Reproduce locally:
```bash
python scripts/run_benchmark.py
```

Dataset: `data/multilingual_benchmark.json` (**480 cases**: 4 languages × 10 scenarios × 12 cases, seed `202604`, `include_hard_cases=True`).

| Language | TP | FP | FN | TN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `en` | 96 | 3 | 0 | 21 | 0.9697 | 1.0000 | 0.9846 | 0.1250 |
| `hi` | 96 | 1 | 0 | 23 | 0.9897 | 1.0000 | 0.9948 | 0.0417 |
| `mr` | 96 | 3 | 0 | 21 | 0.9697 | 1.0000 | 0.9846 | 0.1250 |
| `hinglish` | 96 | 4 | 0 | 20 | 0.9600 | 1.0000 | 0.9796 | 0.1667 |
| **Overall** | **384** | **11** | **0** | **85** | **0.9722** | **1.0000** | **0.9859** | **0.1146** |

- Latency: mean `13.35 ms`, p50 `13.70 ms`, p95 `17.13 ms`, p99 `18.59 ms`, throughput `74.6 req/s`, peak RAM `0.29 MB`.
- False positives (`11` total, `0` false negatives): `hinglish:grounded_paraphrase:UNSUPPORTED` (4), `en:grounded_paraphrase:UNSUPPORTED` (3), `mr:grounded_paraphrase:UNSUPPORTED` (3), `hi:grounded_paraphrase:UNSUPPORTED` (1).
- Why: Pure lexical/BM25/char-ngram/hash-embedding scorers cannot bridge low-overlap semantic paraphrases across registers; plug in a neural encoder implementing `DenseEmbedder` to reduce paraphrase FPR.
