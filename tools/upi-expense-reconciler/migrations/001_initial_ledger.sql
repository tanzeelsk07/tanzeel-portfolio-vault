-- 001_initial_ledger.sql: Core UPI transaction, bank settlement, and findings tables.
CREATE TABLE IF NOT EXISTS upi_tx (
    tx_id TEXT PRIMARY KEY,
    ref_id TEXT NOT NULL,
    tx_date TEXT NOT NULL,
    month TEXT NOT NULL,
    merchant TEXT NOT NULL,
    vpa TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL,
    tx_type TEXT NOT NULL,
    status TEXT NOT NULL,
    amount REAL NOT NULL,
    institution TEXT NOT NULL DEFAULT 'generic_upi',
    currency TEXT NOT NULL DEFAULT 'INR'
);

CREATE TABLE IF NOT EXISTS bank_tx (
    bank_id TEXT PRIMARY KEY,
    ref_id TEXT NOT NULL,
    tx_date TEXT NOT NULL,
    status TEXT NOT NULL,
    amount REAL NOT NULL,
    institution TEXT NOT NULL DEFAULT 'generic_bank',
    narration TEXT NOT NULL DEFAULT '',
    merchant_hint TEXT NOT NULL DEFAULT '',
    currency TEXT NOT NULL DEFAULT 'INR'
);

CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    finding_id TEXT NOT NULL DEFAULT '',
    batch_id TEXT NOT NULL DEFAULT 'default',
    code TEXT NOT NULL,
    severity TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'reconcile',
    tx_id TEXT NOT NULL,
    ref_id TEXT NOT NULL,
    detail TEXT NOT NULL,
    risk_score INTEGER NOT NULL DEFAULT 0,
    reason_codes TEXT NOT NULL DEFAULT '[]',
    recommended_action TEXT NOT NULL DEFAULT '',
    amount_delta REAL NOT NULL DEFAULT 0.0,
    matched_ids TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS match_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL DEFAULT 'default',
    match_type TEXT NOT NULL,
    confidence REAL NOT NULL,
    upi_tx_ids TEXT NOT NULL,
    bank_ids TEXT NOT NULL,
    ref_ids TEXT NOT NULL,
    amount_upi REAL NOT NULL,
    amount_bank REAL NOT NULL,
    settlement_lag_hours REAL,
    note TEXT NOT NULL DEFAULT ''
);
