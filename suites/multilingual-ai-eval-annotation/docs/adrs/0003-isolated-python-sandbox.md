# ADR 0003: Isolated Subprocess Python Sandbox with Static Pre-Gate

## Status
Accepted

## Decision
Combine Python AST static pre-gating with isolated subprocess execution (`python -I`, minimal env, temp dir, strict timeout, output caps), skipping sandbox execution whenever `CRITICAL` dynamic-code or `shell=True` findings are detected.

## Consequences
Blocks obvious unsafe code immediately while catching real logic failures and infinite loops deterministically in local/CI pipelines.
