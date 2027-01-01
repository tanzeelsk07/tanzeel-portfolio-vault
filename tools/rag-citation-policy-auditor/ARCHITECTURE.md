# Architecture — RAG Citation & Policy Auditor

## System Overview
`rag-citation-policy-auditor` separates pure domain logic (`src/rag_auditor/`) from I/O adapters, reporters, and the zero-build companion browser UI (`index.html`).

```mermaid
flowchart LR
  S["Source Policy/Doc"] --> C["Clause Splitter"]
  A["AI Answer"] --> C
  C --> M["Lexical + Cosine Matcher"]
  M --> V["Numeric & Exception Verifiers"]
  V --> R["JSON / Markdown / Gate Exit Code"]
```

## Module Boundaries
- **Domain & Models:** Typed dataclasses with zero I/O side effects so rules stay deterministically unit-testable.
- **CLI Layer (`cli.py`):** Argument parsing, exit codes, and multi-format report dispatch.
- **Reporters:** Self-contained formatters outputting JSON, Markdown, CSV, or standalone HTML without external runtime packages.
