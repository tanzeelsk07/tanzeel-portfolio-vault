/* Controller wiring the 4-tab UE5 & UEFN QA Workbench in offline or live FastAPI mode. */
(() => {
  const { makeFrames, RUBRIC_PRESETS, UEFN_DEFAULT } = window.UE5_QA_DATA;
  const LOCAL = window.UE5_LOCAL_QA;
  let apiLive = false;
  let currentFrames = makeFrames(160, "hitchy_combat", 303);
  const uefnState = structuredClone(UEFN_DEFAULT);

  const $ = (id) => document.getElementById(id);
  const gateClass = (g) => (g === "PASS" ? "pill-pass" : g === "WARN" ? "pill-warn" : g === "FAIL" || g === "REJECT" || g === "CRITICAL" ? "pill-fail" : "pill-info");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // Theme toggle following <meta name="color-scheme"> pattern.
  $("theme-toggle-btn").addEventListener("click", () => {
    const meta = document.querySelector('meta[name="color-scheme"]');
    const osDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const renderedDark = meta.content === "dark" || (meta.content === "light dark" && osDark);
    const target = renderedDark ? "light" : "dark";
    const matchesOs = (target === "dark") === osDark;
    if (matchesOs) {
      meta.content = "light dark";
      try { localStorage.removeItem("color-scheme"); } catch (_) {}
    } else {
      meta.content = target;
      try { localStorage.setItem("color-scheme", target); } catch (_) {}
    }
  });

  // Tabs with keyboard arrow support.
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
  function selectTab(target) {
    for (const tab of tabs) {
      const active = tab === target;
      tab.setAttribute("aria-selected", String(active));
      const panel = document.getElementById(tab.getAttribute("aria-controls"));
      panel.hidden = !active;
    }
    target.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
  tabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => selectTab(tab));
    tab.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") selectTab(tabs[(idx + 1) % tabs.length]);
      if (e.key === "ArrowLeft") selectTab(tabs[(idx - 1 + tabs.length) % tabs.length]);
    });
  });

  async function apiPost(path, payload) {
    const base = $("api-base-url").value.trim().replace(/\/$/, "");
    const res = await fetch(`${base}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  $("connect-api-btn").addEventListener("click", async () => {
    const pill = $("mode-pill");
    const base = $("api-base-url").value.trim().replace(/\/$/, "");
    try {
      const res = await fetch(`${base}/health`);
      if (!res.ok) throw new Error();
      const body = await res.json();
      apiLive = body.status === "ok";
      pill.textContent = `Live API v${body.version}`;
      pill.className = "pill pill-pass";
    } catch (_) {
      apiLive = false;
      pill.textContent = "Offline Engine";
      pill.className = "pill pill-offline";
    }
  });

  function renderTelemetry(rep, frames) {
    const kpis = [
      ["Avg FPS", rep.avg_fps.toFixed(1), `${rep.avg_frame_time_ms.toFixed(2)} ms mean`],
      ["1% Low FPS", rep.low_1_pct_fps.toFixed(1), "Slowest 1% tail"],
      ["0.1% Low FPS", rep.low_0_1_pct_fps.toFixed(1), "Worst stutter floor"],
      ["p95 Frame", `${rep.p95_frame_time_ms.toFixed(2)} ms`, `p99: ${rep.p99_frame_time_ms.toFixed(2)} ms`],
      ["Over 60 FPS", `${rep.over_60_budget_pct.toFixed(1)}%`, `${rep.over_60_budget_count} / ${rep.frame_count}`],
      ["Hitch Spikes", String(rep.hitch_count), `GC:${rep.gc_hitch_count} PSO:${rep.shader_hitch_count}`],
    ];
    $("telemetry-kpis").innerHTML = kpis.map(([l, v, s]) => `<div class="kpi-card"><div class="kpi-label">${esc(l)}</div><div class="kpi-value">${esc(v)}</div><div class="kpi-sub">${esc(s)}</div></div>`).join("");

    // SVG frame-time timeline with 16.67ms & 8.33ms budget lines.
    const w = 720, h = 210, pad = 28;
    const maxY = Math.max(25, ...frames.map((f) => f.frame_time_ms)) * 1.08;
    const sx = (i) => pad + (i / Math.max(1, frames.length - 1)) * (w - pad * 1.4);
    const sy = (v) => h - pad - (v / maxY) * (h - pad * 1.6);
    const pts = frames.map((f, i) => `${sx(i).toFixed(1)},${sy(f.frame_time_ms).toFixed(1)}`).join(" ");
    $("frame-chart-wrap").innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Frame time chart in milliseconds">
        <line x1="${pad}" y1="${sy(16.67)}" x2="${w - 10}" y2="${sy(16.67)}" stroke="var(--fail)" stroke-dasharray="5 4" stroke-width="1.2"/>
        <text x="${pad + 4}" y="${sy(16.67) - 4}" fill="var(--fail)" font-size="10" font-family="JetBrains Mono">16.67ms (60 FPS)</text>
        <line x1="${pad}" y1="${sy(8.33)}" x2="${w - 10}" y2="${sy(8.33)}" stroke="var(--pass)" stroke-dasharray="4 4" stroke-width="1.2"/>
        <text x="${pad + 4}" y="${sy(8.33) - 4}" fill="var(--pass)" font-size="10" font-family="JetBrains Mono">8.33ms (120 FPS)</text>
        <polyline fill="none" stroke="var(--accent)" stroke-width="1.8" points="${pts}"/>
        <text x="${pad}" y="${h - 8}" fill="var(--text-muted)" font-size="10" font-family="JetBrains Mono">Frame 0</text>
        <text x="${w - 80}" y="${h - 8}" fill="var(--text-muted)" font-size="10" font-family="JetBrains Mono">Frame ${frames.length - 1}</text>
      </svg>`;

    $("dominant-bottleneck").textContent = rep.dominant_bottleneck;
    const total = Math.max(1, rep.frame_count);
    $("bottleneck-bars").innerHTML = Object.entries(rep.bottleneck_breakdown).map(([name, cnt]) => {
      const pct = ((cnt / total) * 100).toFixed(1);
      return `<div class="bar-row"><div class="bar-meta"><span>${esc(name)}</span><span class="mono">${cnt} (${pct}%)</span></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div></div>`;
    }).join("");

    $("hitch-count-label").textContent = `${rep.hitches.length} event(s)`;
    $("hitch-table").querySelector("tbody").innerHTML = rep.hitches.slice(0, 40).map((e) =>
      `<tr><td class="mono">#${e.frame_index}</td><td class="mono">${e.frame_time_ms.toFixed(2)} ms</td><td><span class="pill pill-warn">${esc(e.kind)}</span></td><td>${esc(e.dominant_thread)}</td><td>${esc(e.detail)}</td></tr>`
    ).join("") || '<tr><td colspan="5" class="muted">No hitches detected in this trace.</td></tr>';
  }

  async function runTelemetry() {
    const scenario = $("trace-scenario").value;
    if (!currentFrames.length) currentFrames = makeFrames(160, scenario, 303);
    const rep = apiLive
      ? await apiPost("/v1/telemetry/analyze", { build_id: scenario, frames: currentFrames }).catch(() => LOCAL.analyzeFrames(currentFrames, scenario))
      : LOCAL.analyzeFrames(currentFrames, scenario);
    renderTelemetry(rep, currentFrames);
  }

  $("trace-scenario").addEventListener("change", () => {
    currentFrames = makeFrames(160, $("trace-scenario").value, 303);
    runTelemetry();
  });

  $("trace-file").addEventListener("change", async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    const txt = await file.text();
    try {
      if (file.name.endsWith(".json")) {
        const parsed = JSON.parse(txt);
        currentFrames = Array.isArray(parsed) ? parsed : parsed.frames || [];
      } else {
        const [hdr, ...rows] = txt.trim().split(/\r?\n/);
        const cols = hdr.split(",").map((c) => c.trim());
        currentFrames = rows.map((r, idx) => {
          const vals = r.split(",");
          const obj = { frame_index: idx };
          cols.forEach((c, ci) => { obj[c] = Number(vals[ci] || 0); });
          return obj;
        }).filter((f) => f.frame_time_ms > 0);
      }
      runTelemetry();
    } catch (_) {}
  });
  $("run-telemetry-btn").addEventListener("click", runTelemetry);

  async function runRegression() {
    const mode = $("reg-candidate-select").value;
    const bFrames = makeFrames(180, "balanced", 101);
    const cFrames = mode === "balanced_noisy" ? makeFrames(180, "balanced", 209) : makeFrames(180, mode, 202);
    const p95Fail = Number($("reg-p95-fail").value) || 12;
    const hitchFail = Number($("reg-hitch-fail").value) || 3;
    const rep = apiLive
      ? await apiPost("/v1/regression/compare", { baseline_build_id: "ue54-baseline", candidate_build_id: mode, baseline_frames: bFrames, candidate_frames: cFrames, thresholds: { p95_fail_pct: p95Fail, hitch_delta_fail: hitchFail } }).catch(() => LOCAL.compareBuilds(LOCAL.analyzeFrames(bFrames, "ue54-baseline"), LOCAL.analyzeFrames(cFrames, mode), p95Fail, hitchFail))
      : LOCAL.compareBuilds(LOCAL.analyzeFrames(bFrames, "ue54-baseline"), LOCAL.analyzeFrames(cFrames, mode), p95Fail, hitchFail);
    $("reg-summary").textContent = rep.summary;
    const pill = $("reg-gate-pill");
    pill.textContent = rep.gate;
    pill.className = `pill ${gateClass(rep.gate)}`;
    $("reg-table").querySelector("tbody").innerHTML = rep.deltas.map((d) =>
      `<tr><td class="mono">${esc(d.metric)}</td><td class="mono">${d.baseline}</td><td class="mono">${d.candidate}</td><td class="mono">${d.delta >= 0 ? "+" : ""}${d.delta}</td><td><span class="pill ${gateClass(d.status)}">${esc(d.status)}</span></td><td>${esc(d.reason)}</td></tr>`
    ).join("");
    $("reg-reasons").innerHTML = rep.reasons.length ? rep.reasons.map((r) => `<li>${esc(r)}</li>`).join("") : "<li>All regression guardrails passed.</li>";
  }
  $("run-regression-btn").addEventListener("click", runRegression);

  async function runRubric() {
    const lang = $("rubric-lang").value;
    const code = $("rubric-editor").value;
    const rep = apiLive
      ? await apiPost("/v1/rubric/grade", { language: lang, code, filename: `editor.${lang === "verse" ? "verse" : "cpp"}` }).catch(() => LOCAL.gradeRubric(code, lang))
      : LOCAL.gradeRubric(code, lang);
    const pill = $("rubric-verdict-pill");
    pill.textContent = rep.verdict;
    pill.className = `pill ${gateClass(rep.verdict)}`;
    $("rubric-score-bar").innerHTML = `<span>Score: <strong>${rep.score.toFixed(0)} / 100</strong></span><span>Blocking: ${rep.blocking_count} · Lines: ${rep.lines_scanned}</span>`;
    $("rubric-findings").innerHTML = rep.findings.map((f) => `
      <div class="finding-card">
        <div class="card-head"><strong>${esc(f.rule_id)}</strong><span class="pill ${gateClass(f.severity)}">${esc(f.severity)} · L${f.line}</span></div>
        <div class="muted">${esc(f.title)}</div>
        <pre>${esc(f.excerpt)}</pre>
        <div>${esc(f.remediation)}</div>
      </div>`).join("") || '<div class="finding-card">Clean pass — zero static rubric defects detected.</div>';
  }
  $("rubric-preset").addEventListener("change", () => {
    const preset = RUBRIC_PRESETS[$("rubric-preset").value];
    $("rubric-lang").value = preset.lang;
    $("rubric-editor").value = preset.code;
    runRubric();
  });
  $("run-rubric-btn").addEventListener("click", runRubric);

  async function renderUefn() {
    const rep = apiLive
      ? await apiPost("/v1/uefn/audit", uefnState).catch(() => LOCAL.auditUefn(uefnState))
      : LOCAL.auditUefn(uefnState);
    const pill = $("uefn-gate-pill");
    pill.textContent = rep.gate;
    pill.className = `pill ${gateClass(rep.gate)}`;
    $("uefn-summary").textContent = `${rep.used_units.toLocaleString()} / ${rep.ceiling_units.toLocaleString()} units (${rep.utilization_pct}%) · Net ${rep.network_utilization_pct}% · Peak voices ${rep.audio_voice_peak}`;
    $("uefn-findings").innerHTML = rep.findings.map((f) => `<li><strong>[${esc(f.category)}/${esc(f.severity)}]</strong> ${esc(f.message)}</li>`).join("");

    const s = 380;
    const circles = uefnState.audio_zones.map((z) => {
      const cx = z.x * s, cy = z.y * s;
      const rOut = (z.outer / 1000) * s;
      const rIn = (z.inner / 1000) * s;
      return `<g><circle cx="${cx}" cy="${cy}" r="${rOut}" fill="var(--accent)" fill-opacity="0.14" stroke="var(--accent)" stroke-dasharray="4 3"/><circle cx="${cx}" cy="${cy}" r="${rIn}" fill="var(--brass)" fill-opacity="0.28" stroke="var(--brass)"/><text x="${cx}" y="${cy + 4}" text-anchor="middle" fill="var(--text-primary)" font-size="11" font-family="JetBrains Mono">${esc(z.id)} (${z.max_voices}v)</text></g>`;
    }).join("");
    $("audio-map-wrap").innerHTML = `<svg viewBox="0 0 ${s} ${s * 0.72}" width="100%" role="img" aria-label="UEFN spatial audio zone overlap map">${circles}</svg>`;
  }

  $("uefn-sliders").innerHTML = Object.entries(uefnState.tiers).map(([tier, val]) => `
    <div class="slider-row">
      <label for="tier-${tier}">${esc(tier)} <span id="val-${tier}" class="mono">${val.toLocaleString()}</span></label>
      <input id="tier-${tier}" type="range" min="0" max="45000" step="200" value="${val}">
    </div>`).join("");
  Object.keys(uefnState.tiers).forEach((tier) => {
    $(`tier-${tier}`).addEventListener("input", (ev) => {
      const v = Number(ev.target.value);
      uefnState.tiers[tier] = v;
      $(`val-${tier}`).textContent = v.toLocaleString();
      renderUefn();
    });
  });
  $("uefn-net-slider").addEventListener("input", (ev) => {
    const v = Number(ev.target.value);
    uefnState.network_kbps_per_client = v;
    $("uefn-net-val").textContent = v.toFixed(1);
    renderUefn();
  });

  // Initial render across all 4 tabs.
  $("rubric-editor").value = RUBRIC_PRESETS.cpp_bad_multi.code;
  runTelemetry();
  runRegression();
  runRubric();
  renderUefn();
})();
