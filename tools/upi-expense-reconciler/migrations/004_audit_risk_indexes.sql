-- 004_audit_risk_indexes.sql: Covering indexes for high-throughput lookup and drill-down.
CREATE INDEX IF NOT EXISTS idx_upi_ref_id ON upi_tx (ref_id);
CREATE INDEX IF NOT EXISTS idx_upi_month_cat ON upi_tx (month, category);
CREATE INDEX IF NOT EXISTS idx_upi_merchant_date ON upi_tx (merchant, tx_date);
CREATE INDEX IF NOT EXISTS idx_upi_institution ON upi_tx (institution);
CREATE INDEX IF NOT EXISTS idx_bank_ref_id ON bank_tx (ref_id);
CREATE INDEX IF NOT EXISTS idx_bank_status_date ON bank_tx (status, tx_date);
CREATE INDEX IF NOT EXISTS idx_findings_batch_code ON findings (batch_id, code);
CREATE INDEX IF NOT EXISTS idx_findings_severity_risk ON findings (severity, risk_score DESC);
CREATE INDEX IF NOT EXISTS idx_findings_ref_id ON findings (ref_id);
CREATE INDEX IF NOT EXISTS idx_match_links_batch ON match_links (batch_id, match_type);
