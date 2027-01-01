/* Main Precision Editorial workbench controller supporting Offline & Live FastAPI modes */

import { BENCHMARK_SNAPSHOT, PRESET_SCHEMAS, SAMPLE_CASES } from "./demo-data.js";
import { healLocally } from "./local-healer.js";

const els = {
  themeToggle: document.getElementById("theme-toggle"),
  modeSelect: document.getElementById("mode-select"),
  apiUrlInput: document.getElementById("api-url"),
  presetSelect: document.getElementById("preset-select"),
  policySelect: document.getElementById("policy-select"),
  healBtn: document.getElementById("heal-btn"),
  resetBtn: document.getElementById("reset-btn"),
  rawInput: document.getElementById("raw-input"),
  schemaInput: document.getElementById("schema-input"),
  samplePills: document.getElementById("sample-pills"),
  statusBadge: document.getElementById("status-badge"),
  kpiStatus: document.getElementById("kpi-status"),
  kpiConfidence: document.getElementById("kpi-confidence"),
  kpiSteps: document.getElementById("kpi-steps"),
  kpiPatch: document.getElementById("kpi-patch"),
  kpiLatency: document.getElementById("kpi-latency"),
  outputJson: document.getElementById("output-json"),
  outputPatch: document.getElementById("output-patch"),
  outputDiff: document.getElementById("output-diff"),
  traceList: document.getElementById("trace-list"),
  benchmarkBody: document.getElementById("benchmark-body"),
  tabButtons: Array.from(document.querySelectorAll(".tab-btn")),
  tabPanels: Array.from(document.querySelectorAll("[data-tab-panel]")),
  engineNote: document.getElementById("engine-note")
};

let activeSampleId = SAMPLE_CASES[0].id;

function setColorScheme(mode) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) meta.setAttribute("content", mode);
  localStorage.setItem("jsh-color-scheme", mode);
  els.themeToggle.textContent = mode === "dark" ? "Light Theme" : "Dark Theme";
}

function initTheme() {
  const saved = localStorage.getItem("jsh-color-scheme");
  const initial = saved === "light" || saved === "dark"
    ? saved
    : window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  setColorScheme(initial);
  els.themeToggle.addEventListener("click", () => {
    const cur = document.querySelector('meta[name="color-scheme"]')?.getAttribute("content") || "dark";
    setColorScheme(cur === "dark" ? "light" : "dark");
  });
}

function renderSamplePills() {
  els.samplePills.innerHTML = "";
  for (const sample of SAMPLE_CASES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `sample-pill${sample.id === activeSampleId ? " active" : ""}`;
    btn.textContent = sample.label;
    btn.addEventListener("click", () => {
      activeSampleId = sample.id;
      els.presetSelect.value = sample.preset;
      els.policySelect.value = sample.policy;
      els.rawInput.value = sample.raw;
      els.schemaInput.value = JSON.stringify(PRESET_SCHEMAS[sample.preset], null, 2);
      renderSamplePills();
      runHeal();
    });
    els.samplePills.appendChild(btn);
  }
}

function renderBenchmarkTable() {
  els.benchmarkBody.innerHTML = "";
  for (const row of BENCHMARK_SNAPSHOT) {
    const tr = document.createElement("tr");
    const cls = row.recoverable
      ? (row.permissive >= 90 ? "" : "warn")
      : (row.permissive === 0 ? "" : "danger");
    const typeLabel = row.recoverable ? "Recoverable" : "Unrecoverable";
    tr.innerHTML = `
      <th scope="row">${row.taxonomy}</th>
      <td data-label="Class"><span class="badge ${row.recoverable ? "badge-info" : "badge-danger"}">${typeLabel}</span></td>
      <td data-label="Strict" class="mono">${row.strict.toFixed(1)}%</td>
      <td data-label="Permissive" class="mono">${row.permissive.toFixed(1)}%</td>
      <td data-label="Profile"><div class="bar-track"><div class="bar-fill ${cls}" style="width:${row.recoverable ? row.permissive : (100 - row.permissive)}%"></div></div></td>
    `;
    els.benchmarkBody.appendChild(tr);
  }
}

function switchTab(target) {
  for (const btn of els.tabButtons) {
    btn.setAttribute("aria-selected", btn.dataset.tab === target ? "true" : "false");
  }
  for (const panel of els.tabPanels) {
    panel.hidden = panel.dataset.tabPanel !== target;
  }
}

function formatDiff(diffText) {
  if (!diffText) return "No diff emitted.";
  return diffText.split("\n").map((line) => {
    const esc = line.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    if (line.startsWith("+") && !line.startsWith("+++")) return `<span class="diff-add">${esc}</span>`;
    if (line.startsWith("-") && !line.startsWith("---")) return `<span class="diff-del">${esc}</span>`;
    return esc;
  }).join("\n");
}

function renderResult(res, engineLabel) {
  const badgeClass =
    res.status === "valid" || res.status === "repaired"
      ? "badge-success"
      : res.status === "schema_invalid"
        ? "badge-warning"
        : "badge-danger";

  els.statusBadge.className = `badge ${badgeClass}`;
  els.statusBadge.textContent = res.status.toUpperCase();

  els.kpiStatus.textContent = res.status;
  els.kpiConfidence.textContent = `${(res.confidence * 100).toFixed(1)}%`;
  els.kpiSteps.textContent = String((res.trace || []).length);
  els.kpiPatch.textContent = String((res.patch || []).length);
  els.kpiLatency.textContent = `${Number(res.processing_ms || 0).toFixed(2)} ms`;
  els.engineNote.textContent = engineLabel;

  if (res.repaired_text) {
    els.outputJson.textContent = res.repaired_text;
  } else {
    els.outputJson.textContent = JSON.stringify(
      { error: res.parse_error || "No recoverable JSON output.", diagnostics: res.diagnostics || [] },
      null,
      2
    );
  }
  els.outputPatch.textContent = JSON.stringify(res.patch || [], null, 2);
  els.outputDiff.innerHTML = formatDiff(res.diff || "");

  els.traceList.innerHTML = "";
  const items = [];
  for (const step of res.trace || []) {
    items.push({
      isDiag: false,
      head: `#${step.step} · ${step.stage} · ${step.kind}`,
      tail: `conf ${(step.confidence * 100).toFixed(0)}%`,
      body: `${step.message} (${step.path})`
    });
  }
  for (const diag of res.diagnostics || []) {
    items.push({
      isDiag: true,
      head: `${diag.code} · line ${diag.line}:${diag.column}`,
      tail: diag.recoverable ? "RECOVERABLE" : "UNRECOVERABLE",
      body: diag.message
    });
  }
  for (const err of res.schema_errors || []) {
    items.push({
      isDiag: true,
      head: "SCHEMA_VIOLATION",
      tail: "ERROR",
      body: err
    });
  }
  if (!items.length) {
    const li = document.createElement("li");
    li.className = "trace-item";
    li.textContent = "Clean input — zero repairs or diagnostics needed.";
    els.traceList.appendChild(li);
    return;
  }
  for (const it of items) {
    const li = document.createElement("li");
    li.className = `trace-item${it.isDiag ? " diagnostic" : ""}`;
    li.innerHTML = `<div class="trace-meta"><span>${it.head}</span><span>${it.tail}</span></div><div>${it.body}</div>`;
    els.traceList.appendChild(li);
  }
}

async function runHeal() {
  const raw = els.rawInput.value;
  const policy = els.policySelect.value;
  let schema = null;
  if (els.schemaInput.value.trim()) {
    try {
      schema = JSON.parse(els.schemaInput.value);
    } catch (err) {
      els.statusBadge.className = "badge badge-danger";
      els.statusBadge.textContent = "BAD SCHEMA";
      els.outputJson.textContent = `Schema JSON parse error: ${err.message}`;
      return;
    }
  }

  if (els.modeSelect.value === "api") {
    const base = els.apiUrlInput.value.trim().replace(/\/+$/, "");
    try {
      const resp = await fetch(`${base}/v1/heal`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ raw, schema, policy, include_diff: true, include_patch: true })
      });
      if (!resp.ok) {
        const text = await resp.text();
        throw new Error(`HTTP ${resp.status}: ${text}`);
      }
      const data = await resp.json();
      renderResult(data, `Live FastAPI (${base})`);
      return;
    } catch (err) {
      const fallback = healLocally(raw, schema, policy);
      renderResult(fallback, `API unreachable (${err.message}); showing offline engine result`);
      return;
    }
  }

  const res = healLocally(raw, schema, policy);
  renderResult(res, "Offline browser engine");
}

function init() {
  initTheme();
  for (const key of Object.keys(PRESET_SCHEMAS)) {
    const opt = document.createElement("option");
    opt.value = key;
    opt.textContent = key;
    els.presetSelect.appendChild(opt);
  }
  const initial = SAMPLE_CASES[0];
  els.presetSelect.value = initial.preset;
  els.policySelect.value = initial.policy;
  els.rawInput.value = initial.raw;
  els.schemaInput.value = JSON.stringify(PRESET_SCHEMAS[initial.preset], null, 2);

  renderSamplePills();
  renderBenchmarkTable();

  els.presetSelect.addEventListener("change", () => {
    els.schemaInput.value = JSON.stringify(PRESET_SCHEMAS[els.presetSelect.value], null, 2);
    runHeal();
  });
  els.policySelect.addEventListener("change", runHeal);
  els.modeSelect.addEventListener("change", runHeal);
  els.healBtn.addEventListener("click", runHeal);
  els.resetBtn.addEventListener("click", () => {
    els.rawInput.value = SAMPLE_CASES[0].raw;
    els.presetSelect.value = SAMPLE_CASES[0].preset;
    els.policySelect.value = SAMPLE_CASES[0].policy;
    els.schemaInput.value = JSON.stringify(PRESET_SCHEMAS[SAMPLE_CASES[0].preset], null, 2);
    activeSampleId = SAMPLE_CASES[0].id;
    renderSamplePills();
    runHeal();
  });

  for (const btn of els.tabButtons) {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  }

  document.addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") {
      ev.preventDefault();
      runHeal();
    }
  });

  runHeal();
}

init();
