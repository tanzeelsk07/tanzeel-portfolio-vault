window.ECOM_OPS_DEMO = {
  queue: [
    { id: "TKT-901", intent: "FRAUD_OR_CHARGEBACK", tier: "vip", age: 4.5, sla: 6, risk: 0.85, load: 1.2 },
    { id: "TKT-902", intent: "REFUND_PENDING", tier: "plus", age: 11.0, sla: 12, risk: 0.62, load: 1.05 },
    { id: "TKT-903", intent: "WRONG_OR_DAMAGED_ITEM", tier: "standard", age: 21.0, sla: 24, risk: 0.45, load: 0.9 },
    { id: "TKT-904", intent: "DELIVERY_DELAY", tier: "standard", age: 9.0, sla: 24, risk: 0.25, load: 0.7 },
    { id: "TKT-905", intent: "WARRANTY_CLAIM", tier: "plus", age: 3.5, sla: 12, risk: 0.18, load: 0.6 },
  ],
  journeys: [
    { id: "J1", rev: 4200, tps: [{ ch: "meta_ads", d: 14 }, { ch: "google_search", d: 6 }, { ch: "upi", d: 0.2 }] },
    { id: "J2", rev: 6800, tps: [{ ch: "google_search", d: 9 }, { ch: "whatsapp_crm", d: 2 }, { ch: "email", d: 1 }, { ch: "upi", d: 0.1 }] },
    { id: "J3", rev: 2900, tps: [{ ch: "organic", d: 11 }, { ch: "email", d: 3 }, { ch: "upi", d: 0.3 }] },
    { id: "J4", rev: 5100, tps: [{ ch: "meta_ads", d: 5 }, { ch: "whatsapp_crm", d: 0.5 }] },
    { id: "J5", rev: 3600, tps: [{ ch: "organic", d: 1 }] },
    { id: "J6", rev: 7400, tps: [{ ch: "meta_ads", d: 18 }, { ch: "email", d: 7 }, { ch: "google_search", d: 2 }, { ch: "upi", d: 0.1 }] },
  ],
  cohorts: [
    { cohort: "2026-07", m0: 100, m1: 42, m2: 31, m3: 24, m4: 19 },
    { cohort: "2026-08", m0: 100, m1: 46, m2: 34, m3: 27, m4: null },
    { cohort: "2026-09", m0: 100, m1: 49, m2: 37, m3: null, m4: null },
    { cohort: "2026-10", m0: 100, m1: 52, m2: null, m3: null, m4: null },
  ]
};
