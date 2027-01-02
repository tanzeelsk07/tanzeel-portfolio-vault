# ADR 0003: Single-Plugin Consolidation for UE5 & UEFN Reference Modules

## Status
Accepted

## Context
Maintaining 24 separate micro-directories with duplicated `Build.cs` and island manifest boilerplate fragmented review patterns and created drift.

## Decision
Consolidate the 12 UE5 modules into one coherent `ue5_plugin/CombatArchitecturePlugin/` (`.uplugin`, unified `CombatArchitecture.Build.cs`, `Public/`, `Private/`, `Shaders/`, `Config/`, `Evaluation/`) and the 12 UEFN modules into `uefn_verse/`. Enforce clean rubric scores (`100.0 / PASS`) on every reference file via automated `pytest`.

## Consequences
Single build descriptor, zero boilerplate duplication, and continuous self-verification between the static rubric grader and reference game code.
