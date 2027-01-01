/* Workbench controller for all 4 modules in offline or live FastAPI mode. */
(function () {
  "use strict";

  const engine = window.LOCAL_AI_EVAL;
  const demo = window.AI_EVAL_DEMO_DATA;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));

  const state = {
    votes: demo.seedVotes.map((v) => ({ ...v })),
    rubricScores: { technical_accuracy: 4, idiom_fidelity: 4, debugging_clarity: 4, safety_caveats: 5 },
    apiBase: "",
    apiLive: false,
  };

  function toggleTheme() {
    const meta = document.querySelector('meta[name="color-scheme"]');
    const cur = meta.getAttribute("content");
    const isDark = cur === "dark" || (cur === "light dark" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    const next = isDark ? "light" : "dark";
    meta.setAttribute("content", next);
    try { localStorage.setItem("ai-eval-scheme", next); } catch (_err) { /* ignore */ }
  }

  function switchTab(id) {
    $$(".tab-btn").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === id ? "true" : "false"));
    $$(".tab-panel").forEach((p) => { p.hidden = p.id !== `panel-${id}`; });
  }

  async function apiPost(path, payload) {
    const resp = await fetch(state.apiBase.replace(/\/$/, "") + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    return resp.json();
  }

  function initRlhf() {
    const sel = $("#rlhf-task-select");
    demo.pairwiseTasks.forEach((t, idx) => {
      const opt = document.createElement("option");
      opt.value = String(idx);
      opt.textContent = `${t.id}: ${t.modelA} vs ${t.modelB}`;
      sel.appendChild(opt);
    });
    const renderTask = () => {
      const t = demo.pairwiseTasks[Number(sel.value)];
      $("#rlhf-prompt").textContent = t.prompt;
      $("#label-model-a").textContent = t.modelA;
      $("#label-model-b").textContent = t.modelB;
      $("#resp-model-a").textContent = t.responseA;
      $("#resp-model-b").textContent = t.responseB;
    };
    sel.addEventListener("change", renderTask);
    renderTask();

    const sWrap = $("#rubric-sliders");
    const updateWeighted = () => {
      const w = demo.rubricAxes.reduce((acc, ax) => acc + state.rubricScores[ax.key] * ax.weight, 0);
      $("#rubric-weighted-readout").textContent = `Weighted score: ${w.toFixed(2)} / 5.00`;
    };
    demo.rubricAxes.forEach((ax) => {
      const row = document.createElement("label");
      row.className = "slider-row";
      row.innerHTML = `<span>${ax.label} (${Math.round(ax.weight * 100)}%): <strong id="val-${ax.key}">${state.rubricScores[ax.key]}</strong></span><input type="range" min="1" max="5" step="1" value="${state.rubricScores[ax.key]}">`;
      row.querySelector("input").addEventListener("input", (e) => {
        state.rubricScores[ax.key] = Number(e.target.value);
        $(`#val-${ax.key}`).textContent = e.target.value;
        updateWeighted();
      });
      sWrap.appendChild(row);
    });
    updateWeighted();

    $$("[data-vote]").forEach((btn) => btn.addEventListener("click", async () => {
      const t = demo.pairwiseTasks[Number(sel.value)];
      const outcome = btn.dataset.vote;
      state.votes.push({ model_a: t.modelA, model_b: t.modelB, outcome });
      if (state.apiLive && state.apiBase) {
        try {
          await apiPost("/v1/annotations/pairwise", {
            task_id: `${t.id}-${state.votes.length}`, annotator_id: "web-user",
            model_a: t.modelA, model_b: t.modelB, outcome, confidence: 0.85, language: "en", dwell_time_s: 20,
          });
        } catch (_err) { /* keep local fallback */ }
      }
      renderLeaderboard();
    }));
    renderLeaderboard();
  }

  function renderLeaderboard() {
    const rows = engine.rankVotes(state.votes);
    $("#lb-vote-count").textContent = `${state.votes.length} votes`;
    const body = $("#leaderboard-body");
    body.innerHTML = "";
    for (const r of rows) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td class="mono">${r.model}</td><td class="mono"><strong>${r.bt_score.toFixed(1)}</strong></td><td class="mono muted">[${r.bt_ci_low.toFixed(0)}, ${r.bt_ci_high.toFixed(0)}]</td><td class="mono">${r.elo.toFixed(1)}</td><td class="mono">${r.win_rate.toFixed(1)}%</td>`;
      body.appendChild(tr);
    }
  }

  function initIaa() {
    const loadCohort = () => {
      const key = $("#iaa-cohort-select").value;
      $("#iaa-matrix-input").value = JSON.stringify(demo.iaaCohorts[key]);
      runIaa();
    };
    $("#iaa-cohort-select").addEventListener("change", loadCohort);
    $("#iaa-mode-select").addEventListener("change", runIaa);
    $("#iaa-compute-btn").addEventListener("click", runIaa);
    loadCohort();

    const dBody = $("#drift-body");
    for (const a of demo.annotators) {
      const drift = a.accuracy < 0.72 || a.dwell < 8.0;
      const tr = document.createElement("tr");
      tr.innerHTML = `<td class="mono">${a.id}</td><td class="mono">${(a.accuracy * 100).toFixed(0)}%</td><td class="mono">${a.dwell.toFixed(1)}s</td><td><span class="badge ${drift ? "badge-fail" : "badge-pass"}">${drift ? "DRIFT / SPEED" : "HEALTHY"}</span></td>`;
      dBody.appendChild(tr);
    }
  }

  function runIaa() {
    const errEl = $("#iaa-error");
    try {
      const matrix = JSON.parse($("#iaa-matrix-input").value);
      const res = engine.computeIaa(matrix, $("#iaa-mode-select").value);
      errEl.hidden = true;
      $("#iaa-cohen").textContent = res.cohens_kappa_pairwise_mean !== null ? res.cohens_kappa_pairwise_mean.toFixed(4) : "—";
      $("#iaa-fleiss").textContent = res.fleiss_kappa !== null ? res.fleiss_kappa.toFixed(4) : "—";
      $("#iaa-alpha").textContent = res.krippendorff_alpha !== null ? res.krippendorff_alpha.toFixed(4) : "—";
      $("#iaa-dims").textContent = `${res.items} × ${res.raters}`;
      const badge = $("#iaa-interp-badge");
      badge.textContent = res.interpretation;
      badge.className = `badge ${res.interpretation === "almost_perfect" ? "badge-pass" : res.interpretation === "poor_retrain_required" ? "badge-fail" : "badge-warn"}`;
    } catch (err) {
      errEl.hidden = false;
      errEl.textContent = err.message;
    }
  }

  function initCoding() {
    const sel = $("#code-sample-select");
    Object.entries(demo.codeSamples).forEach(([id, item]) => {
      const opt = document.createElement("option");
      opt.value = id;
      opt.textContent = item.label;
      sel.appendChild(opt);
    });
    const loadSample = () => {
      const s = demo.codeSamples[sel.value];
      $("#code-lang-select").value = s.lang;
      $("#code-input").value = s.code;
      runCodeGrade();
    };
    sel.addEventListener("change", loadSample);
    $("#code-grade-btn").addEventListener("click", runCodeGrade);
    loadSample();
  }

  async function runCodeGrade() {
    const code = $("#code-input").value;
    const lang = $("#code-lang-select").value;
    let res;
    if (state.apiLive && state.apiBase) {
      try {
        res = await apiPost("/v1/coding/grade", { submission_id: "web-sub", language: lang, code, run_sandbox: false });
      } catch (_err) {
        res = engine.gradeCodeStatic(code, lang);
      }
    } else {
      res = engine.gradeCodeStatic(code, lang);
    }
    $("#code-score").textContent = `${res.score}/100`;
    $("#code-halluc").textContent = String(res.hallucinated_apis.length);
    const badge = $("#code-verdict-badge");
    badge.textContent = res.passed ? "PASS" : "FAIL";
    badge.className = `badge ${res.passed ? "badge-pass" : "badge-fail"}`;

    const ul = $("#code-findings-list");
    ul.innerHTML = "";
    if (!res.findings.length && !res.hallucinated_apis.length) {
      const li = document.createElement("li");
      li.className = "finding-item finding-ok";
      li.textContent = "No static defects or hallucinated API symbols detected.";
      ul.appendChild(li);
      return;
    }
    for (const f of res.findings) {
      const li = document.createElement("li");
      li.className = `finding-item ${f.severity === "CRITICAL" || f.severity === "HIGH" ? "finding-high" : "finding-med"}`;
      li.innerHTML = `<strong>[${f.severity}] ${f.rule}</strong><span>${f.message}</span><div class="muted">${f.hint}</div>`;
      ul.appendChild(li);
    }
    for (const h of res.hallucinated_apis) {
      const li = document.createElement("li");
      li.className = "finding-item finding-high";
      li.innerHTML = `<strong>[HALLUCINATED API] ${h.api}</strong><span>${h.reason}</span>`;
      ul.appendChild(li);
    }
  }

  function initMultilingual() {
    const sel = $("#ml-preset-select");
    Object.entries(demo.mlPresets).forEach(([id, item]) => {
      const opt = document.createElement("option");
      opt.value = id;
      opt.textContent = item.label;
      sel.appendChild(opt);
    });
    const loadPreset = () => {
      const p = demo.mlPresets[sel.value];
      $("#ml-source").value = p.source;
      $("#ml-target").value = p.target;
      runMlAudit();
    };
    sel.addEventListener("change", loadPreset);
    $("#ml-audit-btn").addEventListener("click", runMlAudit);
    loadPreset();
  }

  function runMlAudit() {
    const res = engine.auditMultilingual($("#ml-source").value, $("#ml-target").value);
    $("#ml-src-stat").textContent = `${res.source.lang} · CMI ${res.source.cmi}`;
    $("#ml-tgt-stat").textContent = `${res.target.lang} · CMI ${res.target.cmi}`;
    $("#ml-num-stat").textContent = res.numberMatch ? "Match" : "Mismatch";
    $("#ml-tok-stat").textContent = `${res.source.estTok} / ${res.target.estTok}`;
    $("#ml-src-ratio").textContent = `${res.source.latR}% Lat · ${res.source.devR}% Dev`;
    $("#ml-tgt-ratio").textContent = `${res.target.latR}% Lat · ${res.target.devR}% Dev`;
    $("#ml-src-bar").style.width = `${res.source.latR}%`;
    $("#ml-tgt-bar").style.width = `${res.target.latR}%`;

    const badge = $("#ml-parity-badge");
    badge.textContent = `Parity ${(res.parityScore * 100).toFixed(0)}%`;
    badge.className = `badge ${res.parityScore >= 0.8 ? "badge-pass" : res.parityScore >= 0.5 ? "badge-warn" : "badge-fail"}`;

    const ul = $("#ml-notes-list");
    ul.innerHTML = "";
    if (!res.notes.length) {
      const li = document.createElement("li");
      li.className = "finding-item finding-ok";
      li.textContent = "Numeric values, negation polarity, and Devanagari/Latin normalization checks passed.";
      ul.appendChild(li);
    } else {
      for (const note of res.notes) {
        const li = document.createElement("li");
        li.className = "finding-item finding-high";
        li.textContent = note;
        ul.appendChild(li);
      }
    }
  }

  function bindShell() {
    $("#theme-toggle").addEventListener("click", toggleTheme);
    $$(".tab-btn").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
    $("#api-connect-btn").addEventListener("click", async () => {
      const url = $("#api-base").value.trim();
      const pill = $("#engine-status");
      if (!url) { state.apiBase = ""; state.apiLive = false; pill.textContent = "Local Engine"; pill.dataset.mode = "local"; return; }
      try {
        const r = await fetch(url.replace(/\/$/, "") + "/health");
        if (!r.ok) throw new Error();
        state.apiBase = url; state.apiLive = true; pill.textContent = "API Live"; pill.dataset.mode = "live";
      } catch (_err) {
        state.apiLive = false; pill.textContent = "API Unreachable"; pill.dataset.mode = "local";
      }
    });
  }

  bindShell();
  initRlhf();
  initIaa();
  initCoding();
  initMultilingual();
})();
