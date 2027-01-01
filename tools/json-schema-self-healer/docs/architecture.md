# Architecture Overview

`json-schema-self-healer` is organized as a deterministic, zero-external-service compiler pipeline inside `src/json_healer/`.

## Pipeline Stages

1. **Lexer (`src/json_healer/lexer/`)**
   - `tokens.py`: Immutable `Token` dataclass with `TokenKind`, `raw`, decoded `value`, `line`, and `column`.
   - `scanner.py`: Normalizes Unicode curly quotes, strips markdown code fences (closed and unclosed), trims leading/trailing conversational prose, discards `//`, `/* */`, and `#` comments, parses single/double-quoted strings with lookahead escaping for unescaped inner quotes, recognizes bare identifier keys, normalizes `True`/`False`/`None`/`undefined`/`NaN`/`Infinity`, and parses `0x`, `0b`, `0o`, leading-`+`, trailing-`.`, and underscore-separated numeric literals.

2. **Parser (`src/json_healer/parser/`)**
   - `parser.py`: Recursive-descent parser consuming the fault-tolerant token stream with explicit nesting depth guard (`max_depth=64` default). Recovers missing commas, trailing commas, bare keys, missing colons, and truncated closing delimiters (`}`, `]`) while explicitly emitting unrecoverable diagnostics for `EMPTY_INPUT`, `PROSE_NO_JSON`, `DANGLING_KEY`, `NESTING_DEPTH_EXCEEDED`, and `UNEXPECTED_CHARACTER`.

3. **Schema Healer & Validator (`src/json_healer/schema_healer/`)**
   - `refs.py`: Local JSON Pointer `$ref` resolution (`#/$defs/...`, `#`). External network `$ref` URIs are rejected with `SchemaResolutionError`, and circular references are halted via an immutable `seen` set.
   - `validator.py`: Draft 2020-12 subset validator supporting `type` (single/union), `const`, `enum`, `allOf`, `anyOf`, `oneOf`, `not`, `if`/`then`/`else`, `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `multipleOf`, `minLength`, `maxLength`, `pattern`, `format` (`email`, `uri`, `uuid`, `date`, `date-time`), `minItems`, `maxItems`, `uniqueItems`, `items`, `required`, `properties`, `additionalProperties`, `minProperties`, and `maxProperties`.
   - `healer.py`: Strict mode performs zero semantic mutation. Permissive mode performs string/float-to-integer coercion, numeric string coercion, boolean alias coercion, scalar-to-array wrapping, Levenshtein fuzzy enum matching (`<= 0.45` ratio), typo key relocation, missing required `default` injection, `uniqueItems` deduplication, and `additionalProperties: false` pruning.

4. **Patch & Explainability (`src/json_healer/patch/`)**
   - `rfc6902.py`: Generates and applies RFC 6902 JSON Patch arrays (`add`, `remove`, `replace`) with RFC 6901 pointer escaping (`~` → `~0`, `/` → `~1`) and emits unified diffs.

5. **Pipeline Orchestrator (`src/json_healer/pipeline.py`)**
   - Wires all stages, assigns sequential step IDs, computes weighted confidence (`0.0` for unrecoverable, `0.0–0.49` for schema-invalid, `0.50–0.99` for repaired, `1.0` for untouched valid inputs), updates thread-safe Prometheus counters, and emits `HealResponse`.

6. **Surfaces (`api/`, `sdk/`, `cli.py`, `web/`)**
   - `api/`: FastAPI service on port `8002` with `ObservabilityMiddleware` (`X-Request-ID`, structured JSON logs, payload size guard, Prometheus timing), CORS, custom `HealerError` handlers, and static serving of the Precision Editorial workbench.
   - `sdk/`: Typed synchronous (`HealerClient`) and asynchronous (`AsyncHealerClient`) `httpx` clients.
   - `cli.py`: Preserves legacy `--input`/`--schema`/`--batch-jsonl`/`--show-diff` flags and `heal_payload()` contract while exposing v3 subcommands (`heal`, `batch`, `validate`, `eval`, `openapi`, `serve`).
   - `web/`: Modular vanilla ES-module UI supporting both zero-backend offline repair and live FastAPI execution.

## Package Layout

```text
src/json_healer/
├── api/            # FastAPI routes, middleware, ASGI server
├── coding_eval/    # Unbiased pass@k evaluator & Draft 2020-12 presets
├── lexer/          # Fault-tolerant tokenizer & line:col scanner
├── parser/         # Error-recovering recursive-descent parser
├── patch/          # RFC 6902 patch generator/applier & unified diff
├── schema_healer/  # Local $ref resolver, validator, policy healer
├── sdk/            # Sync & async httpx typed clients
├── cli.py          # Legacy + v3 CLI entrypoints
├── compat.py       # Backward-compatible dict facade
├── config.py       # Env-driven Settings model
├── exceptions.py   # Stable error_code -> HTTP status hierarchy
├── generator.py    # Deterministic 12-taxonomy adversarial corpus generator
├── logging_config.py
├── metrics.py      # Thread-safe OpenMetrics registry
├── pipeline.py     # Unified end-to-end orchestrator
└── schemas.py      # Strict Pydantic v2 contracts
```
