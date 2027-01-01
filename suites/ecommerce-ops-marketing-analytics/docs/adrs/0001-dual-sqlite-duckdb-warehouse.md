# ADR 0001: Dual SQLite WAL + DuckDB Arrow Warehouse

## Status
Accepted

## Decision
Persist operational writes in SQLite WAL for safe concurrent ACID mutations and execute analytical SQL models (`sql/*.sql`) inside ephemeral in-memory DuckDB instances reading PyArrow tables.

## Consequences
Eliminates file-locking contention between OLTP ticket updates and OLAP cohort/RFM scans with zero external server dependency.
