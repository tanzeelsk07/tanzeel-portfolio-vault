# ADR 0003: W3C DTCG Alias Graph Resolution

## Status
Accepted

## Context
Multi-brand systems share primitive ramps referenced semantically via `{group.token}` aliases. Unchecked recursion risks infinite loops on circular configs.

## Decision
Flatten nested `$value` trees into dot-delimited keys and resolve alias references via memoized DFS carrying an immutable `frozenset` of active ancestors. Reject missing targets, non-string `$value` fields, and cycles with `DtcgParseError` (`HTTP 400`).

## Consequences
Supports arbitrary brand aliasing cleanly across all 9 exporters while staying deterministic and DoS-safe.
