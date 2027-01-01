/* Workbench controller: theme toggle, live/local mode, table filtering, keyboard shortcuts, export */
(() => {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
  const fmtInr = (n) => `₹${Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

  let currentReport = null;
  let filteredFindings = [];
  let activeIndex = 0;

  // Color-scheme toggle adhering to modern light-dark meta pattern
  const metaScheme = document.querySelector('meta[name="color-scheme"]');
  function systemScheme() {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function renderedScheme() {
    const cur = metaScheme.content;
    return cur === 'light dark' ? systemScheme() : cur;
  }
  $('theme-toggle').addEventListener('click', () => {
    const target = renderedScheme() === 'dark' ? 'light' : 'dark';
    const sys = systemScheme();
    if (target === sys) {
      try { localStorage.removeItem('upi-color-scheme'); } catch {}
      metaScheme.content = 'light dark';
    } else {
      try { localStorage.setItem('upi-color-scheme', target); } catch {}
      metaScheme.content = target;
    }
  });
  window.addEventListener('storage', (ev) => {
    if (ev.key === 'upi-color-scheme') {
      metaScheme.content = ev.newValue || 'light dark';
    }
  });

  // Load demo fixtures
  function loadDemo() {
    $('upi-input').value = window.UPI_DEMO_DATA.upiCsv;
    $('bank-input').value = window.UPI_DEMO_DATA.bankCsv;
  }

  function renderKpis(rep) {
    const s = rep.summary;
    $('kpi-grid').innerHTML = [
      ['UPI / Bank Rows', `${s.upi_rows} / ${s.bank_rows}`, `${s.clean_matches} exact matches`],
      ['Match Rate', `${((s.match_rate || 0) * 100).toFixed(1)}%`, `${s.findings_count} anomalies`],
      ['Gross Spend', fmtInr(s.gross_spend), `Refunds ${fmtInr(s.total_refunds)}`],
      ['Net Spend', fmtInr(s.net_spend), `${s.processing_ms ?? 0} ms runtime`],
    ].map(([lbl, val, sub]) => `<div class="kpi-card"><div class="kpi-label">${esc(lbl)}</div><div class="kpi-val">${esc(val)}</div><div class="kpi-sub">${esc(sub)}</div></div>`).join('');
  }

  function renderCharts(rep) {
    const catEntries = Object.entries(rep.category_totals || {}).slice(0, 6);
    const anomEntries = Object.entries(rep.anomaly_counts || {}).slice(0, 6);
    window.UpiCharts.renderBarChart($('chart-categories'), catEntries, {
      color: 'var(--accent)',
      formatter: (v) => `₹${Math.round(v)}`,
    });
    window.UpiCharts.renderBarChart($('chart-anomalies'), anomEntries, {
      color: 'var(--brass)',
      formatter: (v) => `${v}`,
    });
  }

  function renderDetail(item) {
    const box = $('detail-box');
    if (!item) {
      box.innerHTML = '<em>No finding selected. Click any row or press <span class="kbd">j</span> / <span class="kbd">k</span>.</em>';
      return;
    }
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-block-end:8px;">
        <strong><span class="mono">${esc(item.finding_id)}</span> &middot; <code>${esc(item.code)}</code></strong>
        <span class="badge badge-${esc(item.severity)}">${esc(item.severity)} &middot; RISK ${esc(item.risk_score)}</span>
      </div>
      <dl class="detail-grid" style="margin:0;">
        <div class="detail-kv"><dt>TX / Bank ID</dt><dd>${esc(item.tx_id)}</dd></div>
        <div class="detail-kv"><dt>Reference / UTR</dt><dd>${esc(item.ref_id)}</dd></div>
        <div class="detail-kv"><dt>Pipeline Stage</dt><dd>${esc(item.stage)}</dd></div>
        <div class="detail-kv"><dt>INR Delta</dt><dd>${fmtInr(item.amount_delta)}</dd></div>
      </dl>
      <p style="margin:10px 0 6px;color:var(--ink-primary);">${esc(item.detail)}</p>
      <p style="margin:0;color:var(--ink-secondary);"><strong>Reason Codes:</strong> <code>${esc((item.reason_codes || []).join(', '))}</code><br><strong>Recommended Action:</strong> ${esc(item.recommended_action)}</p>`;
  }

  function applyFilters() {
    if (!currentReport) return;
    const sev = $('filter-sev').value;
    const q = $('filter-search').value.trim().toLowerCase();
    filteredFindings = (currentReport.findings || []).filter((f) => {
      if (sev !== 'ALL' && f.severity !== sev) return false;
      if (q && !`${f.code} ${f.tx_id} ${f.ref_id} ${f.detail}`.toLowerCase().includes(q)) return false;
      return true;
    });
    activeIndex = 0;
    const tbody = $('findings-tbody');
    tbody.innerHTML = filteredFindings.map((f, idx) => `
      <tr data-idx="${idx}" class="${idx === activeIndex ? 'is-active' : ''}">
        <th scope="row">${esc(f.finding_id)}</th>
        <td data-label="Severity"><span class="badge badge-${esc(f.severity)}">${esc(f.severity)}</span></td>
        <td data-label="Risk" class="mono">${esc(f.risk_score)}</td>
        <td data-label="Code" class="mono">${esc(f.code)}</td>
        <td data-label="TX ID" class="mono">${esc(f.tx_id)}</td>
        <td data-label="Ref / UTR" class="mono">${esc(f.ref_id)}</td>
        <td data-label="Detail">${esc(f.detail)}</td>
      </tr>`).join('');
    tbody.querySelectorAll('tr').forEach((tr) => {
      tr.addEventListener('click', () => {
        activeIndex = Number(tr.dataset.idx);
        highlightRow();
      });
    });
    renderDetail(filteredFindings[0]);
    $('status-right').textContent = `${filteredFindings.length} of ${currentReport.findings.length} findings shown`;
  }

  function highlightRow() {
    const rows = $('findings-tbody').querySelectorAll('tr');
    rows.forEach((tr, i) => tr.classList.toggle('is-active', i === activeIndex));
    if (rows[activeIndex]) rows[activeIndex].scrollIntoView({ block: 'nearest' });
    renderDetail(filteredFindings[activeIndex]);
  }

  async function runReconcile() {
    const mode = $('run-mode').value;
    const upiCsv = $('upi-input').value;
    const bankCsv = $('bank-input').value;
    $('status-left').textContent = mode === 'live' ? 'Calling FastAPI /v1/reconcile/upload…' : 'Running local browser reconciliation…';
    try {
      if (mode === 'live') {
        currentReport = await window.UpiReconcilerClient.reconcileRemote($('api-base').value, upiCsv, bankCsv);
        $('status-left').textContent = `Live API batch: ${currentReport.batch_id}`;
      } else {
        currentReport = window.UpiReconcilerClient.reconcileLocal(upiCsv, bankCsv, {
          dupWindow: $('opt-dup').value,
          tolerance: $('opt-tol').value,
          highValue: $('opt-hv').value,
        });
        $('status-left').textContent = `Static browser mode (${currentReport.summary.processing_ms} ms)`;
      }
      renderKpis(currentReport);
      renderCharts(currentReport);
      applyFilters();
    } catch (err) {
      $('status-left').textContent = `Error: ${err.message}`;
    }
  }

  function downloadFile(content, filename, type) {
    const blob = new Blob([content], { type });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  $('run-btn').addEventListener('click', runReconcile);
  $('reset-demo-btn').addEventListener('click', () => { loadDemo(); runReconcile(); });
  $('filter-sev').addEventListener('change', applyFilters);
  $('filter-search').addEventListener('input', applyFilters);
  $('export-json-btn').addEventListener('click', () => {
    if (currentReport) downloadFile(JSON.stringify(currentReport, null, 2), 'reconciliation-report.json', 'application/json');
  });
  $('export-csv-btn').addEventListener('click', () => {
    if (!currentReport) return;
    const hdr = 'finding_id,severity,risk_score,stage,code,tx_id,ref_id,amount_delta,detail';
    const lines = currentReport.findings.map((f) => [f.finding_id, f.severity, f.risk_score, f.stage, f.code, f.tx_id, f.ref_id, f.amount_delta, `"${String(f.detail).replaceAll('"', '""')}"`].join(','));
    downloadFile([hdr, ...lines].join('\n'), 'reconciliation-findings.csv', 'text/csv');
  });
  $('help-btn').addEventListener('click', () => $('shortcuts-dialog').showModal());

  // Keyboard shortcuts: j/k row nav, / search, r run, t theme, ? shortcuts
  document.addEventListener('keydown', (e) => {
    if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) return;
    if (e.key === 'j' && filteredFindings.length) { activeIndex = Math.min(filteredFindings.length - 1, activeIndex + 1); highlightRow(); }
    else if (e.key === 'k' && filteredFindings.length) { activeIndex = Math.max(0, activeIndex - 1); highlightRow(); }
    else if (e.key === '/') { e.preventDefault(); $('filter-search').focus(); }
    else if (e.key === 'r') { runReconcile(); }
    else if (e.key === 't') { $('theme-toggle').click(); }
    else if (e.key === '?') { $('shortcuts-dialog').showModal(); }
  });

  loadDemo();
  runReconcile();
})();
