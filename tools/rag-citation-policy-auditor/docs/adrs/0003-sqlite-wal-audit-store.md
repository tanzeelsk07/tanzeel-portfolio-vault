# ADR 0003: SQLite WAL with Versioned SQL Migrations for Compliance Storage

- **Status:** Accepted
- **Date:** 2026-10-09

## Decision
Persist audit runs, claim-level verdicts, and policy violations in SQLite WAL mode with idempotent numbered SQL migrations (`migrations/001_*.sql`, `002_*.sql`) and read-only SQL views for daily compliance trends.

## Consequences
Zero external database infrastructure needed for single-node deployments, tests, and CLI history; concurrent reads proceed smoothly while writes serialize cleanly via WAL + thread lock.
