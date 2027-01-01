CREATE TABLE IF NOT EXISTS schema_migrations (
  version INTEGER PRIMARY KEY,
  applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS annotation_tasks (
  task_id TEXT PRIMARY KEY,
  domain TEXT NOT NULL,
  language TEXT NOT NULL,
  prompt_text TEXT NOT NULL,
  is_golden INTEGER NOT NULL DEFAULT 0,
  golden_label TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS rubric_ratings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL,
  annotator_id TEXT NOT NULL,
  rubric_name TEXT NOT NULL,
  scores_json TEXT NOT NULL,
  weighted_score REAL NOT NULL,
  normalized_score REAL NOT NULL,
  passed_safety_gates INTEGER NOT NULL,
  speeding_alert INTEGER NOT NULL,
  language TEXT NOT NULL,
  dwell_time_s REAL NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (task_id, annotator_id, rubric_name)
);

CREATE TABLE IF NOT EXISTS pairwise_votes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL,
  annotator_id TEXT NOT NULL,
  model_a TEXT NOT NULL,
  model_b TEXT NOT NULL,
  outcome TEXT NOT NULL CHECK (outcome IN ('a', 'b', 'tie')),
  confidence REAL NOT NULL,
  language TEXT NOT NULL,
  dwell_time_s REAL NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (task_id, annotator_id, model_a, model_b)
);

CREATE TABLE IF NOT EXISTS golden_calibrations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  annotator_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  predicted_label TEXT NOT NULL,
  golden_label TEXT NOT NULL,
  is_correct INTEGER NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS coding_reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  submission_id TEXT NOT NULL,
  language TEXT NOT NULL,
  passed INTEGER NOT NULL,
  score REAL NOT NULL,
  cyclomatic_complexity INTEGER NOT NULL,
  findings_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS multilingual_audits (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_lang TEXT NOT NULL,
  target_lang TEXT,
  cmi_score REAL NOT NULL,
  parity_score REAL,
  number_match INTEGER,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE VIEW IF NOT EXISTS v_annotator_health AS
SELECT
  annotator_id,
  COUNT(*) AS total_ratings,
  ROUND(AVG(weighted_score), 4) AS avg_weighted_score,
  ROUND(AVG(dwell_time_s), 2) AS avg_dwell_s,
  SUM(speeding_alert) AS speeding_flags,
  SUM(CASE WHEN passed_safety_gates = 0 THEN 1 ELSE 0 END) AS safety_gate_trips
FROM rubric_ratings
GROUP BY annotator_id;

CREATE VIEW IF NOT EXISTS v_pairwise_counts AS
SELECT
  model_a,
  model_b,
  outcome,
  COUNT(*) AS vote_count
FROM pairwise_votes
GROUP BY model_a, model_b, outcome;
