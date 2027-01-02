# ADR 0002: Comment-Aware Static Rubric Engine (No Code Execution)

## Status
Accepted

## Context
Evaluating AI-generated or PR-submitted UE5 C++ and UEFN Verse snippets often lacks a live Unreal Engine toolchain or Fortnite Creative compiler in CI containers. Naive regex scanners produce high false-positive rates on comments and documentation strings.

## Decision
Implement deterministic single-pass lexers (`strip_cpp_comments`, `strip_verse_comments`) that mask comments (including nested Verse `<# #>` blocks) and string literals with spaces while preserving line numbers. Keep rules declarative in `RUBRIC_RULES`.

## Consequences
Sub-millisecond evaluation speed with zero remote-code-execution risk, plus transparent trade-offs documented in `docs/benchmarks.md` for multi-line macros and type-aliased pointers.
