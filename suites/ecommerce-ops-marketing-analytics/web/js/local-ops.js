/* Offline engine mirroring src/ecom_ops/ core logic for browser mode. */
(function (root) {
  "use strict";

  function triage(body, tier, val) {
    const t = String(body || "").toLowerCase();
    const rules = [
      ["FRAUD_OR_CHARGEBACK", ["fraud", "unauthorized", "chargeback", "scam", "dispute"]],
      ["REFUND_PENDING", ["refund", "reversal", "pending", "utr", "money back"]],
      ["WRONG_OR_DAMAGED_ITEM", ["damaged", "broken", "wrong item", "missing part", "defective"]],
      ["DELIVERY_DELAY", ["delayed", "late", "stuck", "courier", "shipment"]],
      ["WARRANTY_CLAIM", ["warranty", "repair", "service center"]],
      ["ACCOUNT_OR_PAYMENT", ["login", "otp", "password", "payment failed", "upi failed"]],
    ];
    let best = "ACCOUNT_OR_PAYMENT";
    let bestHits = [];
    for (const [intent, kws] of rules) {
      const hits = kws.filter((k) => t.includes(k));
      if (hits.length > bestHits.length) { best = intent; bestHits = hits; }
    }
    const urgency = best === "FRAUD_OR_CHARGEBACK" || (tier === "vip" && val >= 10000) ? "P1_CRITICAL" : (best === "REFUND_PENDING" || best === "WRONG_OR_DAMAGED_ITEM" || val >= 5000 ? "P2_HIGH" : "P3_MEDIUM");
    return { intent: best, urgency, matched: bestHits };
  }

  function slaProb(tier, age, load, risk, val) {
    const sla = tier === "vip" ? 6 : tier === "plus" ? 12 : 24;
    const logit = -3.9 + 3.2 * (age / sla) + 1.35 * Math.max(0, load - 0.5) + 1.9 * risk + 0.25 * Math.min(0.8, val / 25000);
    const p = 1 / (1 + Math.exp(-Math.max(-20, Math.min(20, logit))));
    return { sla, prob: Math.round(p * 10000) / 10000, escalate: p >= 0.78 };
  }

  function attribution(journeys, model) {
    const byCh = {};
    let total = 0;
    for (const j of journeys) {
      total += j.rev;
      const n = j.tps.length;
      let w = Array(n).fill(1 / n);
      if (n === 1) w = [1];
      else if (model === "first_touch") w = [1, ...Array(n - 1).fill(0)];
      else if (model === "last_touch") w = [...Array(n - 1).fill(0), 1];
      else if (model === "time_decay") {
        const raw = j.tps.map((tp) => Math.pow(0.5, tp.d / 7));
        const s = raw.reduce((a, b) => a + b, 0);
        w = raw.map((x) => x / s);
      } else if (model === "position_based") {
        w = n === 2 ? [0.5, 0.5] : [0.4, ...Array(n - 2).fill(0.2 / (n - 2)), 0.4];
      }
      j.tps.forEach((tp, i) => { byCh[tp.ch] = (byCh[tp.ch] || 0) + j.rev * w[i]; });
    }
    const sum = Object.values(byCh).reduce((a, b) => a + b, 0);
    return { total, sum, err: Math.abs(sum - total), byCh };
  }

  function erf(x) {
    const s = x < 0 ? -1 : 1;
    const ax = Math.abs(x);
    const t = 1 / (1 + 0.3275911 * ax);
    const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-ax * ax);
    return s * y;
  }

  function abAnalyze(cv, cc, tv, tc) {
    const pc = cc / cv;
    const pt = tc / tv;
    const pool = (cc + tc) / (cv + tv);
    const z = (pt - pc) / Math.sqrt(Math.max(1e-12, pool * (1 - pool) * (1 / cv + 1 / tv)));
    const pVal = 1 - erf(Math.abs(z) / Math.sqrt(2));
    const tot = cv + tv;
    const chi2 = Math.pow(cv - tot * 0.5, 2) / (tot * 0.5) + Math.pow(tv - tot * 0.5, 2) / (tot * 0.5);
    const srmP = 1 - erf(Math.sqrt(chi2) / Math.sqrt(2));
    return { pc, pt, lift: (pt - pc) / Math.max(1e-9, pc), z, pVal, chi2, srmP, srm: srmP < 0.01 };
  }

  root.LOCAL_ECOM_OPS = { triage, slaProb, attribution, abAnalyze };
})(window);
