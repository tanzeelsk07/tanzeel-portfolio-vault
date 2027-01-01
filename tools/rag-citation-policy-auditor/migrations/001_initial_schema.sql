CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_runs (
    audit_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    language TEXT NOT NULL,
    detected_source_language TEXT NOT NULL,
    policy_packs_json TEXT NOT NULL,
    document_ref TEXT NOT NULL DEFAULT '',
    total_claims INTEGER NOT NULL,
    supported INTEGER NOT NULL,
    weak INTEGER NOT NULL,
    flagged INTEGER NOT NULL,
    blocked INTEGER NOT NULL,
    grounded_pct REAL NOT NULL,
    policy_blocks INTEGER NOT NULL,
    policy_warnings INTEGER NOT NULL,
    policy_infos INTEGER NOT NULL,
    fabricated_citations INTEGER NOT NULL,
    compliance_status TEXT NOT NULL,
    processing_ms REAL NOT NULL,
    response_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_runs_created ON audit_runs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_runs_lang ON audit_runs(language);
CREATE INDEX IF NOT EXISTS idx_audit_runs_status ON audit_runs(compliance_status);

CREATE TABLE IF NOT EXISTS claim_verdicts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_id TEXT NOT NULL,
    claim_index INTEGER NOT NULL,
    verdict TEXT NOT NULL,
    language TEXT NOT NULL,
    combined_score REAL NOT NULL,
    lexical_overlap REAL NOT NULL,
    cosine_similarity REAL NOT NULL,
    bm25_score REAL NOT NULL,
    ngram_overlap REAL NOT NULL,
    claim_text TEXT NOT NULL,
    evidence_clause TEXT NOT NULL,
    reason TEXT NOT NULL,
    FOREIGN KEY (audit_id) REFERENCES audit_runs(audit_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_claim_verdicts_audit ON claim_verdicts(audit_id);
CREATE INDEX IF NOT EXISTS idx_claim_verdicts_verdict ON claim_verdicts(verdict);

CREATE TABLE IF NOT EXISTS policy_violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_id TEXT NOT NULL,
    pack_id TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    category TEXT NOT NULL,
    matched_text TEXT NOT NULL,
    claim_index INTEGER,
    message TEXT NOT NULL,
    FOREIGN KEY (audit_id) REFERENCES audit_runs(audit_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_policy_violations_audit ON policy_violations(audit_id);
CREATE INDEX IF NOT EXISTS idx_policy_violations_sev ON policy_violations(severity);
