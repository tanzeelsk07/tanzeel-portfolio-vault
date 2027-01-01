# ADR-0001: Dual-Engine Storage (SQLite WAL + DuckDB OLAP)

- **Status:** Accepted
- **Date:** 2027-01-01

## Context
Payment reconciliation needs two conflicting access patterns:
1. **Transactional OLTP:** Idempotent batch writes, single-row anomaly drill-downs (`GET /v1/anomalies/{finding_id}`), and strict schema migration checksum enforcement with zero external database daemons required for local or single-node deployments.
2. **Vectorized OLAP:** Monthly category cohorts, bank settlement latency percentiles (`quantile_cont` p95/p99), and multi-million-row Parquet aggregations.

## Decision
Use **SQLite 3 (WAL mode, covering indexes, versioned SQL migrations)** as the transactional ledger and **DuckDB** executing read-only parameterized SQL over either SQLite extracts or ZSTD-compressed Parquet files (`upi_transactions.parquet`, `bank_settlements.parquet`).

## Consequences
- Zero external infra required for CLI, CI, and container startup.
- Sub-second OLAP aggregations over 1M–3M+ row Parquet exports without loading full tables into Python objects.
- Write concurrency remains bounded to a single SQLite writer per database file; horizontal multi-replica cloud deployments can swap the ledger adapter for PostgreSQL behind the same `SqliteLedger` interface.
