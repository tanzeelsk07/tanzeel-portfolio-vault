# Changelog

## 3.0.0

- Consolidated core evaluation pipelines, guardrails, rubrics, hallucinated API registries, token-budget estimators, bilingual intent pairs, and confusion-matrix metrics into a unified Python 3.11+ package (`src/ai_eval_suite/`).
- Implemented pure-Python Cohen's Kappa, Fleiss' Kappa, Krippendorff's Alpha (nominal + ordinal), exact zero-sum Elo, and Bradley-Terry MLE leaderboard with Wald 95% confidence intervals.
- Built Python AST static analyzer, SQL/JS/C++ rubric checkers, isolated subprocess test runner with strict timeouts, and unbiased `pass@k` calculator.
- Added English/Hindi/Marathi/Hinglish/MR-EN normalization, Devanagari digit folding, Gambäck–Das CMI, transliteration consistency audits, and bilingual parity checks.
- Added SQLite WAL transactional store with versioned migrations, analytical views, FastAPI service (:8005), Prometheus `/metrics`, typed sync/async `httpx` SDK, CLI, 4-tab Precision Editorial browser Workbench, Kubernetes/Helm/monitoring manifests, CI workflow, reproducible 3-pillar benchmarks, and 3-tier scale dataset builder.
