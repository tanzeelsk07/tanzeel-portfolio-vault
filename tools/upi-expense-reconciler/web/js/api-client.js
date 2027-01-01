/* Client engine: runs identical reconciliation rules locally OR calls live FastAPI server */
window.UpiReconcilerClient = (() => {
  'use strict';

  const SETTLED = new Set(['COMPLETED', 'SETTLED', 'SUCCESS']);
  const PENDING = new Set(['PENDING', 'PROCESSING', 'HOLD']);

  const RISK_BASE = {
    PENDING_VS_SETTLED: [88, 'STATE_MISMATCH_SETTLEMENT', 'Hold payout confirmation until NPCI/bank settles.'],
    REVERSAL_STILL_DEBITED: [82, 'REVERSAL_SETTLEMENT_DRIFT', 'Raise auto-reversal dispute citing UTR/RRN.'],
    DUPLICATE_DEBIT: [76, 'VELOCITY_DUPLICATE_DEBIT', 'Verify double-tap debit and trigger refund.'],
    MISSING_IN_BANK: [72, 'UNSETTLED_MISSING_BANK', 'Check T+1 cut-off and escalate to aggregator.'],
    AMOUNT_MISMATCH: [56, 'SETTLEMENT_AMOUNT_DELTA', 'Audit convenience fee, GST, or partial capture.'],
    ORPHAN_BANK_ENTRY: [52, 'UNMAPPED_BANK_CREDIT', 'Cross-check alternate wallet or NEFT/IMPS export.'],
    SLA_BREACH: [48, 'SETTLEMENT_SLA_EXCEEDED', 'Log breach against bank SLA cohort.'],
    HIGH_VALUE_ALERT: [22, 'HIGH_VALUE_THRESHOLD', 'Route for secondary reviewer approval.'],
    ROUNDING_DIFF: [15, 'PAISA_ROUNDING_DELTA', 'Auto-reconcile delta to rounding ledger.'],
  };

  function parseCsv(text) {
    const lines = text.trim().split(/\r?\n/).filter((l) => l.trim().length > 0);
    if (!lines.length) return [];
    const headers = lines[0].split(',').map((h) => h.trim().toLowerCase());
    return lines.slice(1).map((line) => {
      const vals = line.split(',');
      const obj = {};
      headers.forEach((h, i) => { obj[h] = (vals[i] || '').trim(); });
      return obj;
    });
  }

  function parseAmt(raw) {
    const n = Number(String(raw || '0').replace(/[₹RsINR,\s]/gi, ''));
    return Number.isFinite(n) ? Math.round(n * 100) / 100 : 0;
  }

  function parseDt(raw) {
    const iso = String(raw || '').trim().replace(' ', 'T');
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? new Date(0) : d;
  }

  function reconcileLocal(upiCsv, bankCsv, opts = {}) {
    const t0 = performance.now();
    const dupWindow = Number(opts.dupWindow || 30);
    const tol = Number(opts.tolerance || 0.05);
    const highVal = Number(opts.highValue || 10000);
    const slaHours = Number(opts.slaHours || 48);

    const upiRows = parseCsv(upiCsv).map((r, i) => ({
      tx_id: r.tx_id || r.transaction_id || `UPI-${i + 1}`,
      ref_id: (r.ref_id || r.utr || '').toUpperCase(),
      dateStr: r.date || r.transaction_time || '',
      dt: parseDt(r.date || r.transaction_time),
      merchant: r.merchant || r.merchant_name || 'Unknown',
      category: r.category || 'General',
      tx_type: (r.type || r.transaction_type || 'DEBIT').toUpperCase(),
      status: (r.status || 'COMPLETED').toUpperCase(),
      amount: parseAmt(r.amount || r.amount_inr),
    }));
    const bankRows = parseCsv(bankCsv).map((r, i) => ({
      bank_id: r.bank_id || `BNK-${i + 1}`,
      ref_id: (r.ref_id || r.chq_ref_no || '').toUpperCase(),
      dateStr: r.date || r.value_dt || '',
      dt: parseDt(r.date || r.value_dt),
      status: (r.status || 'SETTLED').toUpperCase(),
      amount: Math.abs(parseAmt(r.amount || r.withdrawal_amt)),
      institution: r.institution || 'generic_bank',
    }));

    const bankByRef = new Map();
    bankRows.forEach((b) => { if (b.ref_id) bankByRef.set(b.ref_id, b); });

    const seenRefs = new Set();
    const findings = [];
    const monthly = {};
    const cats = {};
    const recent = [];
    let gross = 0;
    let refunds = 0;
    let clean = 0;
    let seq = 0;

    function push(code, severity, stage, txId, refId, detail, amt = 0, delta = 0, lag = 0) {
      seq += 1;
      const meta = RISK_BASE[code] || [40, 'UNCLASSIFIED_ANOMALY', 'Review manually.'];
      let score = meta[0];
      const reasons = [meta[1]];
      if (amt >= highVal) { score += 10; reasons.push('EXCEEDS_HIGH_VALUE_LIMIT'); }
      if (delta >= 50) { score += 4; reasons.push('MATERIAL_INR_DELTA'); }
      if (lag > slaHours) { score += 6; reasons.push('EXCEEDS_SETTLEMENT_SLA'); }
      findings.push({
        finding_id: `FND-${String(seq).padStart(5, '0')}`,
        code,
        severity,
        stage,
        tx_id: txId,
        ref_id: refId,
        detail,
        risk_score: Math.min(100, score),
        reason_codes: reasons,
        recommended_action: meta[2],
        amount_delta: Math.round(delta * 100) / 100,
      });
    }

    for (const tx of upiRows) {
      const month = (tx.dateStr || '').slice(0, 7) || 'unknown';
      if (tx.amount >= highVal) {
        push('HIGH_VALUE_ALERT', 'LOW', 'hygiene', tx.tx_id, tx.ref_id, `Amount ₹${tx.amount.toFixed(2)} exceeds ₹${highVal.toFixed(0)} threshold.`, tx.amount);
      }
      if (SETTLED.has(tx.status)) {
        if (tx.tx_type === 'REFUND' || tx.tx_type === 'CHARGEBACK') {
          refunds = Math.round((refunds + tx.amount) * 100) / 100;
          monthly[month] = Math.round(((monthly[month] || 0) - tx.amount) * 100) / 100;
          cats[tx.category] = Math.round(((cats[tx.category] || 0) - tx.amount) * 100) / 100;
        } else {
          gross = Math.round((gross + tx.amount) * 100) / 100;
          monthly[month] = Math.round(((monthly[month] || 0) + tx.amount) * 100) / 100;
          cats[tx.category] = Math.round(((cats[tx.category] || 0) + tx.amount) * 100) / 100;
        }
      }
      if (tx.tx_type === 'DEBIT' && tx.status !== 'REVERSED' && tx.status !== 'FAILED') {
        for (const prev of recent) {
          const dm = Math.abs(tx.dt - prev.dt) / 60000;
          if (prev.merchant.toLowerCase() === tx.merchant.toLowerCase() && Math.abs(prev.amount - tx.amount) < 0.005 && dm <= dupWindow) {
            push('DUPLICATE_DEBIT', 'HIGH', 'duplicate_velocity', tx.tx_id, tx.ref_id, `Matches ${prev.tx_id} (${tx.merchant}, ₹${tx.amount.toFixed(2)}) within ${Math.round(dm)} min.`, tx.amount);
            break;
          }
        }
        recent.push(tx);
      }
      const bk = bankByRef.get(tx.ref_id);
      if (bk) {
        seenRefs.add(tx.ref_id);
        const diff = Math.round(Math.abs(tx.amount - bk.amount) * 100) / 100;
        const lagH = Math.max(0, (bk.dt - tx.dt) / 3600000);
        if (SETTLED.has(tx.status) && PENDING.has(bk.status)) {
          push('PENDING_VS_SETTLED', 'CRITICAL', 'exact_utr', tx.tx_id, tx.ref_id, `App ${tx.status}, bank remains ${bk.status}.`, tx.amount, 0, lagH);
        } else if (tx.status === 'REVERSED' && SETTLED.has(bk.status)) {
          push('REVERSAL_STILL_DEBITED', 'HIGH', 'exact_utr', tx.tx_id, tx.ref_id, `App REVERSED while bank settled ₹${bk.amount.toFixed(2)}.`, tx.amount, bk.amount, lagH);
        } else if (diff > tol) {
          push('AMOUNT_MISMATCH', 'MEDIUM', 'exact_utr', tx.tx_id, tx.ref_id, `UPI ₹${tx.amount.toFixed(2)} vs Bank ₹${bk.amount.toFixed(2)} (Δ ₹${diff.toFixed(2)}).`, tx.amount, diff, lagH);
        } else if (diff > 0) {
          push('ROUNDING_DIFF', 'LOW', 'exact_utr', tx.tx_id, tx.ref_id, `Rounding delta ₹${diff.toFixed(2)} within tolerance ₹${tol.toFixed(2)}.`, tx.amount, diff, lagH);
        } else {
          clean += 1;
        }
        if (SETTLED.has(bk.status) && lagH > slaHours) {
          push('SLA_BREACH', 'LOW', 'settlement_sla', tx.tx_id, tx.ref_id, `Settlement lag ${lagH.toFixed(1)}h exceeds SLA ${slaHours}h.`, tx.amount, 0, lagH);
        }
      } else if (tx.ref_id && SETTLED.has(tx.status)) {
        push('MISSING_IN_BANK', 'HIGH', 'orphan_audit', tx.tx_id, tx.ref_id, `No bank settlement for ref_id ${tx.ref_id} (₹${tx.amount.toFixed(2)}).`, tx.amount);
      }
    }

    for (const [ref, bk] of bankByRef.entries()) {
      if (!seenRefs.has(ref)) {
        push('ORPHAN_BANK_ENTRY', 'MEDIUM', 'orphan_audit', bk.bank_id, ref, `Bank ref_id ${ref} (₹${bk.amount.toFixed(2)}) absent from UPI ledger.`, bk.amount);
      }
    }

    findings.sort((a, b) => b.risk_score - a.risk_score);
    const anomalyCounts = {};
    findings.forEach((f) => { anomalyCounts[f.code] = (anomalyCounts[f.code] || 0) + 1; });
    const ms = Math.round((performance.now() - t0) * 100) / 100;
    return {
      batch_id: 'local-browser-batch',
      summary: {
        upi_rows: upiRows.length,
        bank_rows: bankRows.length,
        clean_matches: clean,
        findings_count: findings.length,
        gross_spend: gross,
        total_refunds: refunds,
        net_spend: Math.round((gross - refunds) * 100) / 100,
        match_rate: Math.round((clean / Math.max(1, upiRows.length)) * 1000) / 1000,
        processing_ms: ms,
      },
      monthly_totals: monthly,
      category_totals: cats,
      anomaly_counts: anomalyCounts,
      findings,
    };
  }

  async function reconcileRemote(apiBase, upiCsv, bankCsv) {
    const base = apiBase.replace(/\/$/, '');
    const form = new FormData();
    form.append('upi_file', new Blob([upiCsv], { type: 'text/csv' }), 'upi.csv');
    form.append('bank_file', new Blob([bankCsv], { type: 'text/csv' }), 'bank.csv');
    form.append('batch_label', 'workbench-upload');
    const resp = await fetch(`${base}/v1/reconcile/upload`, { method: 'POST', body: form });
    if (!resp.ok) {
      throw new Error(`API ${resp.status}: ${await resp.text()}`);
    }
    return resp.json();
  }

  return { reconcileLocal, reconcileRemote };
})();
