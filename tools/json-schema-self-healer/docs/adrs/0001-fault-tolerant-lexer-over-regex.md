# ADR 0001: Fault-Tolerant Lexer and Recursive-Descent Parser over Regex Chains

- **Status:** Accepted
- **Date:** 2026-10-01

## Context

Naive JSON-repair scripts apply sequential global regex substitutions (`re.sub(r"'", '"', s)` or stripping `//.*`). These break immediately on valid apostrophes inside double-quoted strings, URLs containing `//` (`https://example.com`), embedded code snippets containing quotes, and nested truncated braces.

## Decision

Implement a dedicated two-stage compiler frontend:
1. A character-level **lexer (`scanner.py`)** that tracks string state, escape sequences, line/column coordinates, comments outside strings, and lookahead quote boundaries.
2. A **recursive-descent parser (`parser.py`)** with a bounded nesting stack (`max_depth=64`) that repairs punctuation errors and closes incomplete containers deterministically while surfacing explicit unrecoverable diagnostics.

## Consequences

- **Positive:** Preserves URLs and apostrophes inside string literals, detects nesting bombs safely, provides exact line:col diagnostics, and guarantees crash-freedom under Hypothesis fuzzing.
- **Negative:** Slightly slower than pure C `json.loads()` on already-valid inputs (still ~1.87 ms mean per request including diff/patch generation).
- **Mitigation:** `pipeline.py` keeps diff/patch flags optional so high-throughput eval batches can disable unified diff formatting.
