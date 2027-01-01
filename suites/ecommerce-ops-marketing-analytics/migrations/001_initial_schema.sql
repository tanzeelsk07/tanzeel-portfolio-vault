CREATE TABLE IF NOT EXISTS schema_migrations (
  version INTEGER PRIMARY KEY,
  applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS orders (
  order_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL,
  order_month TEXT NOT NULL,
  cohort_month TEXT NOT NULL,
  channel TEXT NOT NULL,
  gross_revenue_inr REAL NOT NULL,
  cogs_inr REAL NOT NULL,
  shipping_inr REAL NOT NULL,
  payment_fee_inr REAL NOT NULL,
  marketing_spend_inr REAL NOT NULL,
  refunded INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS support_tickets (
  ticket_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL,
  tier TEXT NOT NULL,
  intent TEXT NOT NULL,
  urgency TEXT NOT NULL,
  order_value_inr REAL NOT NULL,
  age_hours REAL NOT NULL,
  breach_probability REAL NOT NULL,
  escalated INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS refund_cases (
  case_id TEXT PRIMARY KEY,
  reason TEXT NOT NULL,
  eligible INTEGER NOT NULL,
  days_since_request INTEGER NOT NULL,
  sla_compliant INTEGER NOT NULL,
  violations_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS marketing_touchpoints (
  journey_id TEXT NOT NULL,
  touch_order INTEGER NOT NULL,
  channel TEXT NOT NULL,
  days_before_conversion REAL NOT NULL,
  conversion_revenue_inr REAL NOT NULL,
  PRIMARY KEY (journey_id, touch_order)
);
