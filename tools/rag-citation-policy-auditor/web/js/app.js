/* Precision Editorial Audit Viewer controller (Offline + Live FastAPI mode + report downloads) */

import { BENCHMARK_SNAPSHOT, POLICY_CATALOG, PRESETS } from "./demo-data.js";
import { auditLocally } from "./local-auditor.js";

const els = {
  themeToggle: document.getElementById("theme-toggle"),
  modeSelect: document.getElementById("mode-select"),
  apiUrl: document.getElementById("api-url"),
  auditBtn: document.getElementById("audit-btn"),
  dlJsonBtn: document.getElementById("dl-json-btn"),
  dlHtmlBtn: document.getElementById("dl-html-btn"),
  presetStrip: document.getElementById("preset-strip"),
  packToggles: document.getElementById("pack-toggles"),
  sourceInput: document.getElementById("source-input"),
  answerInput: document.getElementById("answer-input"),
  statusBadge: document.getElementById("status-badge"),
  kpiStatus: document.getElementById("kpi-status"),
  kpiGrounded: document.getElementById("kpi-grounded"),
  kpiLang: document.getElementById("kpi-lang"),
  kpiViolations: document.getElementById("kpi-violations"),
  kpiLatency: document.getElementById("kpi-latency"),
  engineNote: document.getElementById("engine-note"),
  highlightView: document.getElementById("highlight-view"),
  claimsBody: document.getElementById("claims-body"),
  violationsList: document.getElementById("violations-list"),
  policyInspector: document.getElementById("policy-inspector"),
  benchmarkBody: document.getElementById("benchmark-body"),
  tabBtns: Array.from(document.querySelectorAll(".tab-btn")),
  tabPanels: Array.from(document.querySelectorAll("[data-tab-panel]"))
};

let activePreset = PRESETS[0].id;
let selectedPacks = new Set(PRESETS[0].packs);
let lastReport = null;

function esc(str) {
  return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function setColorScheme(mode) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) meta.setAttribute("content", mode);
  localStorage.setItem("rcpa-color-scheme", mode);
  els.themeToggle.textContent = mode === "dark" ? "Light Theme" : "Dark Theme";
}

function initTheme() {
  const saved = localStorage.getItem("rcpa-color-scheme");
  const mode = saved === "light" || saved === "dark"
    ? saved
    : window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  setColorScheme(mode);
  els.themeToggle.addEventListener("click", () => {
    const cur = document.querySelector('meta[name="color-scheme"]')?.getAttribute("content") || "dark";
    setColorScheme(cur === "dark" ? "light" : "dark");
  });
}

function renderPresets() {
  els.presetStrip.innerHTML = "";
  for (const p of PRESETS) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `preset-btn${p.id === activePreset ? " active" : ""}`;
    btn.textContent = p.label;
    btn.addEventListener("click", () => {
      activePreset = p.id;
      selectedPacks = new Set(p.packs);
      els.sourceInput.value = p.source;
      els.answerInput.value = p.answer;
      renderPresets();
      renderPackToggles();
      runAudit();
    });
    els.presetStrip.appendChild(btn);
  }
}

function renderPackToggles() {
  els.packToggles.innerHTML = "";
  for (const pack of POLICY_CATALOG) {
    const label = document.createElement("label");
    label.className = "pack-chip";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = selectedPacks.has(pack.pack_id);
    cb.addEventListener("change", () => {
      if (cb.checked) selectedPacks.add(pack.pack_id);
      else selectedPacks.delete(pack.pack_id);
      runAudit();
    });
    label.appendChild(cb);
    label.appendChild(document.createTextNode(pack.pack_id));
    els.packToggles.appendChild(label);
  }
}

function renderPolicyInspector() {
  const rows = [];
  for (const pack of POLICY_CATALOG) {
    for (const r of pack.rules) {
      const cls = r.sev === "BLOCK" ? "badge-block" : r.sev === "WARN" ? "badge-warn" : "badge-info";
      rows.push(
        `<tr><th scope="row" class="mono">${esc(r.id)}</th>` +
        `<td data-label="Pack" class="mono">${esc(pack.pack_id)}</td>` +
        `<td data-label="Severity"><span class="badge ${cls}">${esc(r.sev)}</span></td>` +
        `<td data-label="Rule">${esc(r.title)}</td></tr>`
      );
    }
  }
  els.policyInspector.innerHTML = rows.join("");
}

function renderBenchmark() {
  els.benchmarkBody.innerHTML = BENCHMARK_SNAPSHOT.map((row) =>
    `<tr><th scope="row" class="mono">${row.language.toUpperCase()}</th>` +
    `<td data-label="Cases" class="mono">${row.n}</td>` +
    `<td data-label="Precision" class="mono">${row.precision.toFixed(2)}%</td>` +
    `<td data-label="Recall" class="mono">${row.recall.toFixed(2)}%</td>` +
    `<td data-label="F1" class="mono">${row.f1.toFixed(2)}%</td>` +
    `<td data-label="FPR" class="mono">${row.fpr.toFixed(2)}%</td></tr>`
  ).join("");
}

function claimCssClass(verdict) {
  if (verdict === "SUPPORTED") return "supported";
  if (verdict === "WEAK") return "weak";
  if (verdict === "POLICY_BLOCK") return "policy_block";
  return "hallucinated";
}

function verdictBadgeClass(verdict) {
  if (verdict === "SUPPORTED") return "badge-ok";
  if (verdict === "WEAK") return "badge-warn";
  if (verdict === "POLICY_BLOCK") return "badge-block";
  return "badge-halluc";
}

function renderReport(report, note) {
  lastReport = report;
  const s = report.summary;
  const statusCls = s.compliance_status === "PASS" ? "badge-ok" : s.compliance_status === "WARN" ? "badge-warn" : "badge-block";
  els.statusBadge.className = `badge ${statusCls}`;
  els.statusBadge.textContent = s.compliance_status;

  els.kpiStatus.textContent = s.compliance_status;
  els.kpiGrounded.textContent = `${s.grounded_pct}%`;
  els.kpiLang.textContent = String(report.language || "en").toUpperCase();
  els.kpiViolations.textContent = `${s.policy_blocks}B / ${s.policy_warnings}W`;
  els.kpiLatency.textContent = `${Number(report.processing_ms || 0).toFixed(2)} ms`;
  els.engineNote.textContent = note;

  if (!report.claims.length) {
    els.highlightView.textContent = "No atomic claims detected in answer text.";
  } else {
    els.highlightView.innerHTML = report.claims.map((c) =>
      `<span class="claim-span ${claimCssClass(c.verdict)}" title="${esc(c.reason)}">` +
      `${esc(c.claim)}<span class="claim-tag">[${esc(c.verdict)}]</span></span> `
    ).join("");
  }

  els.claimsBody.innerHTML = report.claims.map((c) =>
    `<tr><th scope="row" class="mono">#${c.index}</th>` +
    `<td data-label="Verdict"><span class="badge ${verdictBadgeClass(c.verdict)}">${esc(c.verdict)}</span></td>` +
    `<td data-label="Overlap" class="mono">${Math.round((c.lexical_overlap || 0) * 100)}%</td>` +
    `<td data-label="Claim">${esc(c.claim)}</td>` +
    `<td data-label="Rationale">${esc(c.reason)}</td></tr>`
  ).join("");

  if (!report.policy_violations || !report.policy_violations.length) {
    els.violationsList.innerHTML = `<li class="viol-item info">No policy rule violations triggered for the selected packs.</li>`;
  } else {
    els.violationsList.innerHTML = report.policy_violations.map((v) => {
      const cls = v.severity === "BLOCK" ? "" : v.severity === "WARN" ? " warn" : " info";
      return `<li class="viol-item${cls}">` +
        `<div class="mono" style="font-size:11px;color:var(--text-muted)">[${esc(v.severity)}] ${esc(v.rule_id)} · ${esc(v.pack_id)}</div>` +
        `<strong>${esc(v.title)}</strong><br/><span>${esc(v.message)}</span>` +
        `<div class="mono" style="font-size:11px;margin-top:4px">match: ${esc(v.matched_text)}</div></li>`;
    }).join("");
  }
}

async function runAudit() {
  const sourceText = els.sourceInput.value;
  const answerText = els.answerInput.value;
  const packs = Array.from(selectedPacks);
  if (!packs.length) packs.push("enterprise_ai_grounding");

  if (els.modeSelect.value === "api") {
    const base = els.apiUrl.value.trim().replace(/\/+$/, "");
    try {
      const resp = await fetch(`${base}/v1/audit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source_text: sourceText,
          answer_text: answerText,
          policy_packs: packs,
          persist: true
        })
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      renderReport(data, `Live FastAPI (${base})`);
      return;
    } catch (err) {
      renderReport(auditLocally(sourceText, answerText, packs), `API unreachable (${err.message}); offline fallback active`);
      return;
    }
  }
  renderReport(auditLocally(sourceText, answerText, packs), "Offline browser engine");
}

function downloadBlob(filename, content, type) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function buildHtmlReport(rep) {
  const rows = rep.claims.map((c) =>
    `<tr><td>${c.index}</td><td><code>${esc(c.verdict)}</code></td><td>${Math.round(c.lexical_overlap * 100)}%</td><td>${esc(c.claim)}</td><td>${esc(c.reason)}</td></tr>`
  ).join("");
  const viols = (rep.policy_violations || []).map((v) =>
    `<li><strong>[${esc(v.severity)}]</strong> <code>${esc(v.rule_id)}</code> — ${esc(v.title)}: ${esc(v.message)}</li>`
  ).join("") || "<li>None</li>";
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Compliance Audit ${esc(rep.audit_id)}</title>` +
    `<style>body{font-family:system-ui,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;color:#0f172a}` +
    `table{width:100%;border-collapse:collapse}th,td{border:1px solid #cbd5e1;padding:8px;text-align:left}th{background:#f1f5f9}</style></head><body>` +
    `<h1>RAG Citation &amp; Policy Compliance Report</h1>` +
    `<p><strong>Audit ID:</strong> ${esc(rep.audit_id)} | <strong>Language:</strong> ${esc(rep.language)} | ` +
    `<strong>Status:</strong> ${esc(rep.summary.compliance_status)} | <strong>Groundedness:</strong> ${rep.summary.grounded_pct}%</p>` +
    `<table><thead><tr><th>#</th><th>Verdict</th><th>Overlap</th><th>Claim</th><th>Reason</th></tr></thead><tbody>${rows}</tbody></table>` +
    `<h2>Policy Violations</h2><ul>${viols}</ul></body></html>`;
}

function switchTab(target) {
  for (const b of els.tabBtns) b.setAttribute("aria-selected", b.dataset.tab === target ? "true" : "false");
  for (const p of els.tabPanels) p.hidden = p.dataset.tabPanel !== target;
}

function init() {
  initTheme();
  els.sourceInput.value = PRESETS[0].source;
  els.answerInput.value = PRESETS[0].answer;
  renderPresets();
  renderPackToggles();
  renderPolicyInspector();
  renderBenchmark();

  els.auditBtn.addEventListener("click", runAudit);
  els.modeSelect.addEventListener("change", runAudit);
  els.dlJsonBtn.addEventListener("click", () => {
    if (lastReport) downloadBlob(`audit-${lastReport.audit_id}.json`, JSON.stringify(lastReport, null, 2), "application/json");
  });
  els.dlHtmlBtn.addEventListener("click", () => {
    if (lastReport) downloadBlob(`audit-${lastReport.audit_id}.html`, buildHtmlReport(lastReport), "text/html");
  });
  for (const b of els.tabBtns) b.addEventListener("click", () => switchTab(b.dataset.tab));
  runAudit();
}

init();
