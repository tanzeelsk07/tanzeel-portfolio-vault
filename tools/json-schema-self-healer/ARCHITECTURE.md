# Architecture — JSON Schema Self-Healer

## System Overview
`json-schema-self-healer` separates pure domain logic (`src/json_healer/`) from I/O adapters, reporters, and the zero-build companion browser UI (`index.html`).

```mermaid
flowchart LR
  Raw["Malformed LLM Output"] --> Rep["repair.py (8-pass lexer)"]
  Rep --> Diff["unified_diff"]
  Rep --> Val["validator.py (Schema subset)"]
  Val --> Out["JSON + Diagnostics + Batch JSONL"]
```

## Module Boundaries
- **Domain & Models:** Typed dataclasses with zero I/O side effects so rules stay deterministically unit-testable.
- **CLI Layer (`cli.py`):** Argument parsing, exit codes, and multi-format report dispatch.
- **Reporters:** Self-contained formatters outputting JSON, Markdown, CSV, or standalone HTML without external runtime packages.
