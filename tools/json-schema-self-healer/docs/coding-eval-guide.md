# Coding-AI Tool-Call Evaluation Guide

`json_healer.coding_eval` scores batches of multi-candidate LLM structured outputs against strict Draft 2020-12 tool-call envelopes.

## Built-In Presets

| Preset | Domain | Key Constraints |
|---|---|---|
| `defect_report` | Static analysis / code review | Required `tool`, `severity`, `line`, `fix`; `additionalProperties: false` |
| `sql_query_call` | Read-only SQL agent tool | Fixed `const: "execute_readonly_sql"`, dialect enum, `limit` `1..1000` |
| `cpp_patch_envelope` | C++ patch proposal | `bug_class` enum, `severity`, `uniqueItems: true` tags |
| `python_eval_result` | Test verdict harness | Local `$ref: "#/$defs/TestCounts"`, regex `task_id`, `confidence` `0..1` |

## Unbiased `pass@k` Estimator

We implement the Codex unbiased estimator:

$$\text{pass@}k = 1 - \frac{\binom{n - c}{k}}{\binom{n}{k}}$$

where `n` is candidate count, `c` is valid candidate count, and `k` is the evaluation cutoff. Comparing raw `json.loads()` validity against healed validity separates **formatting noise** (markdown fences, trailing commas, Python booleans) from **true semantic failure**.

## Running Batch Evals

```bash
# CLI
.venv/bin/json-heal eval data/coding_eval_samples.json --k 1,3

# HTTP API
curl -sS -X POST http://127.0.0.1:8002/v1/eval/coding \
  -H "Content-Type: application/json" \
  -d @data/coding_eval_samples.json
```

Measured across the 384 committed multi-preset samples (`data/coding_eval_samples.json`):
- Raw `json.loads` `pass@1`: **15.62%** · `pass@3`: **46.88%**
- Healed (`permissive`) `pass@1`: **67.88%** (+52.26 pp) · `pass@3`: **86.46%** (+39.58 pp)
