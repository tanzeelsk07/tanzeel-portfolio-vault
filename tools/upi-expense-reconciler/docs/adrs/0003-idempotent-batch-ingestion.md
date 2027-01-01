# ADR-0003: Content-Addressed Idempotent Batch Ingestion

- **Status:** Accepted
- **Date:** 2027-01-01

## Context
Automated cron jobs, webhook retries, and analyst re-uploads frequently submit duplicate bank statements. Without idempotency, anomaly counts inflate and alert rules trigger false spikes.

## Decision
Derive a deterministic SHA-256 `batch_id` (`batch-<12-hex>`) from canonicalized input records and row counts. Store batch metadata in `reconciliation_batches` and support `replace_existing=False` skip-on-duplicate semantics or atomic replace inside a single SQLite transaction.

## Consequences
- Safe retries across network failures and CI pipelines.
- Full traceability from Prometheus counters to `reconciliation_batches` and `quarantine_rows`.
