# Architecture Overview

`multilingual-ai-eval-annotation` organizes evaluation domains into pure, testable Python packages backed by a SQLite WAL store:

- `src/ai_eval_suite/annotation/` — YAML rubric loader, weighted scorer + safety gates, Elo & Bradley-Terry MLE, Cohen/Fleiss/Krippendorff IAA, consensus adjudication, drift detection, and confusion-matrix metrics.
- `src/ai_eval_suite/coding_grader/` — Python AST analyzer, SQL/JS/C++ rubric checks, hallucinated API scanner, isolated subprocess test runner, and `pass@k` estimator.
- `src/ai_eval_suite/multilingual/` — Unicode NFC + Devanagari digit folding, script/CMI profiling, and EN/HI/MR bilingual parity & transliteration audits.
- `src/ai_eval_suite/pipelines/` — Multi-stage code-review trace, strict JSON payload guard, clause-grounding verifier, 40-case regression matrix, prompt-injection guardrails, compile-loop trace, memory-tier spec, and token-budget estimator.
- `src/ai_eval_suite/storage/` & `migrations/` — SQLite WAL transactional store with automatic migration runner and analytical views.
- `src/ai_eval_suite/api/` & `sdk/` — FastAPI REST server (`:8005`) with OpenAPI 3.1 + typed sync/async `httpx` clients.
- `web/` + `index.html` — 4-tab offline-capable Precision Editorial Workbench mirroring core math client-side and upgrading to live FastAPI when connected.
