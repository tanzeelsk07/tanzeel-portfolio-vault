-- 002_idempotent_batches.sql: Batch import audit log and idempotency keys.
CREATE TABLE IF NOT EXISTS reconciliation_batches (
    batch_id TEXT PRIMARY KEY,
    batch_label TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    upi_rows INTEGER NOT NULL,
    bank_rows INTEGER NOT NULL,
    clean_matches INTEGER NOT NULL,
    fuzzy_matches INTEGER NOT NULL DEFAULT 0,
    split_matches INTEGER NOT NULL DEFAULT 0,
    refund_pairs INTEGER NOT NULL DEFAULT 0,
    findings_count INTEGER NOT NULL,
    gross_spend REAL NOT NULL,
    total_refunds REAL NOT NULL,
    net_spend REAL NOT NULL,
    match_rate REAL NOT NULL DEFAULT 0.0,
    sla_breach_count INTEGER NOT NULL DEFAULT 0,
    avg_settlement_lag_hours REAL,
    p95_settlement_lag_hours REAL,
    processing_ms REAL NOT NULL DEFAULT 0.0,
    summary_json TEXT NOT NULL,
    monthly_json TEXT NOT NULL,
    category_json TEXT NOT NULL,
    anomaly_json TEXT NOT NULL,
    stage_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS quarantine_rows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL,
    row_number INTEGER NOT NULL,
    institution TEXT NOT NULL,
    reason TEXT NOT NULL,
    raw_snippet TEXT NOT NULL
);
