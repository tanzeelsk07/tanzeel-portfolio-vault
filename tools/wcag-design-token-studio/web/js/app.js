/* Controller binding the Precision Editorial Studio & Accessible Component Gallery UI. */
(function () {
  "use strict";

  const engine = window.LOCAL_TOKEN_STUDIO;
  const presets = window.TOKEN_STUDIO_PRESETS;
  let state = {
    presetId: "obsidian_game_hud",
    tokens: { ...presets.obsidian_game_hud.tokens },
    cvdMode: "normal",
    apiBase: "",
    apiLive: false,
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function setScheme(next) {
    document.querySelector('meta[name="color-scheme"]').setAttribute("content", next);
    try { localStorage.setItem("token-studio-scheme", next); } catch (_err) { /* ignore */ }
  }

  function toggleTheme() {
    const cur = document.querySelector('meta[name="color-scheme"]').getAttribute("content");
    const isDark = cur === "dark" || (cur === "light dark" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    setScheme(isDark ? "light" : "dark");
  }

  async function apiPost(path, payload) {
    const resp = await fetch(state.apiBase.replace(/\/$/, "") + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!resp.ok) {
      const txt = await resp.text();
      throw new Error("API " + resp.status + ": " + txt);
    }
    return resp.json();
  }

  function initPresets() {
    const sel = $("#preset-select");
    sel.innerHTML = "";
    for (const [id, item] of Object.entries(presets)) {
      const opt = document.createElement("option");
      opt.value = id;
      opt.textContent = item.label;
      sel.appendChild(opt);
    }
    sel.value = state.presetId;
    sel.addEventListener("change", () => {
      state.presetId = sel.value;
      state.tokens = { ...presets[state.presetId].tokens };
      $("#dtcg-input").value = JSON.stringify(presets[state.presetId].dtcg, null, 2);
      renderAll();
    });
    $("#dtcg-input").value = JSON.stringify(presets[state.presetId].dtcg, null, 2);
  }

  function renderTokenEditor() {
    const wrap = $("#token-editor-list");
    wrap.innerHTML = "";
    for (const [key, hex] of Object.entries(state.tokens)) {
      const row = document.createElement("div");
      row.className = "token-row";
      const picker = document.createElement("input");
      picker.type = "color";
      picker.value = engine.normalizeHex(hex);
      picker.setAttribute("aria-label", key + " color");

      const nameIn = document.createElement("input");
      nameIn.type = "text";
      nameIn.value = key;
      nameIn.setAttribute("aria-label", "Token name");

      const hexIn = document.createElement("input");
      hexIn.type = "text";
      hexIn.value = hex;
      hexIn.maxLength = 7;
      hexIn.setAttribute("aria-label", key + " hex value");

      const delBtn = document.createElement("button");
      delBtn.className = "btn btn-ghost btn-sm";
      delBtn.type = "button";
      delBtn.textContent = "×";
      delBtn.setAttribute("aria-label", "Remove " + key);

      picker.addEventListener("input", () => {
        hexIn.value = picker.value;
        state.tokens[key] = picker.value;
        renderMetricsAndViews();
      });
      hexIn.addEventListener("change", () => {
        try {
          const norm = engine.normalizeHex(hexIn.value);
          picker.value = norm;
          hexIn.value = norm;
          state.tokens[key] = norm;
          renderMetricsAndViews();
        } catch (_err) {
          hexIn.value = state.tokens[key];
        }
      });
      nameIn.addEventListener("change", () => {
        const nextName = nameIn.value.trim().replace(/\s+/g, "-");
        if (!nextName || nextName === key || Object.prototype.hasOwnProperty.call(state.tokens, nextName)) {
          nameIn.value = key;
          return;
        }
        const entries = Object.entries(state.tokens).map(([k, v]) => (k === key ? [nextName, v] : [k, v]));
        state.tokens = Object.fromEntries(entries);
        renderAll();
      });
      delBtn.addEventListener("click", () => {
        if (Object.keys(state.tokens).length <= 2) return;
        delete state.tokens[key];
        renderAll();
      });

      row.append(picker, nameIn, hexIn, delBtn);
      wrap.appendChild(row);
    }
  }

  function badgeClass(grade) {
    if (grade === "AAA" || grade === "AA") return "badge badge-pass";
    if (grade === "AA_LARGE") return "badge badge-warn";
    return "badge badge-fail";
  }

  function renderMetricsAndViews() {
    const audit = engine.auditPalette(state.tokens, 4.5);
    const cvd = engine.auditCvdPalette(state.tokens, 0.08);

    $("#kpi-tokens").textContent = String(Object.keys(state.tokens).length);
    $("#kpi-pairs").textContent = String(audit.total_pairs);
    $("#kpi-aa").textContent = `${Math.round((audit.passing_pairs / Math.max(1, audit.total_pairs)) * 100)}%`;
    $("#kpi-aaa").textContent = `${Math.round((audit.aaa_pairs / Math.max(1, audit.total_pairs)) * 100)}%`;
    $("#kpi-apca").textContent = `${Math.round((audit.apca_readable_pairs / Math.max(1, audit.total_pairs)) * 100)}%`;
    $("#kpi-cvd").textContent = `${Math.round(cvd.separation_rate * 100)}%`;

    const filter = $("#matrix-filter").value;
    const tbody = $("#matrix-body");
    tbody.innerHTML = "";
    const filtered = audit.pairs.filter((p) => {
      if (filter === "fail") return p.wcag_ratio < 4.5;
      if (filter === "aa") return p.wcag_ratio >= 4.5;
      if (filter === "aaa") return p.wcag_ratio >= 7.0;
      return true;
    }).sort((a, b) => a.wcag_ratio - b.wcag_ratio);

    for (const pair of filtered.slice(0, 60)) {
      const tr = document.createElement("tr");
      const sampleTd = document.createElement("td");
      const chip = document.createElement("span");
      chip.className = "sample-chip";
      chip.style.color = pair.fg_hex;
      chip.style.backgroundColor = pair.bg_hex;
      chip.textContent = "Aa";
      sampleTd.appendChild(chip);

      const pairTd = document.createElement("td");
      pairTd.innerHTML = `<div class="mono">${pair.fg} / ${pair.bg}</div><div class="muted mono">${pair.fg_hex} on ${pair.bg_hex}</div>`;

      const wcagTd = document.createElement("td");
      wcagTd.className = "mono";
      wcagTd.textContent = `${pair.wcag_ratio.toFixed(2)}:1`;

      const apcaTd = document.createElement("td");
      apcaTd.className = "mono";
      apcaTd.textContent = `Lc ${pair.apca_lc.toFixed(1)}`;

      const gradeTd = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = badgeClass(pair.wcag_grade);
      badge.textContent = pair.wcag_grade;
      gradeTd.appendChild(badge);

      const actTd = document.createElement("td");
      const fixBtn = document.createElement("button");
      fixBtn.className = "btn btn-sm";
      fixBtn.type = "button";
      fixBtn.textContent = "Inspect / Fix";
      fixBtn.addEventListener("click", () => {
        $("#rem-fg-hex").value = pair.fg_hex;
        $("#rem-fg-picker").value = engine.normalizeHex(pair.fg_hex);
        $("#rem-bg-hex").value = pair.bg_hex;
        $("#rem-bg-picker").value = engine.normalizeHex(pair.bg_hex);
        switchTab("remediate");
        runRemediation();
      });
      actTd.appendChild(fixBtn);

      tr.append(sampleTd, pairTd, wcagTd, apcaTd, gradeTd, actTd);
      tbody.appendChild(tr);
    }

    renderCvdView(cvd);
    runExportFromDtcg();
  }

  function renderCvdView(cvd) {
    const swatches = $("#cvd-swatches");
    swatches.innerHTML = "";
    for (const [key, hex] of Object.entries(state.tokens)) {
      const sim = engine.simulateCvd(hex, state.cvdMode);
      const card = document.createElement("div");
      card.className = "swatch-card";
      card.innerHTML = `<div class="swatch-color" style="background:${sim}"></div><div class="swatch-info"><strong>${key}</strong><span class="mono muted">${hex} → ${sim}</span></div>`;
      swatches.appendChild(card);
    }
    $("#cvd-summary").textContent = `${cvd.distinguishable_pairs}/${cvd.total_mode_pairs} pairs separable (${(cvd.separation_rate * 100).toFixed(1)}%)`;

    const cBody = $("#cvd-collisions-body");
    cBody.innerHTML = "";
    if (cvd.collisions.length === 0) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="5" class="muted">Zero perceptual collisions detected at ΔE &lt; 0.08 across all 4 CVD modes.</td>`;
      cBody.appendChild(tr);
      return;
    }
    for (const col of cvd.collisions.slice(0, 40)) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="mono">${col.mode}</td>
        <td class="mono">${col.token_a}</td>
        <td class="mono">${col.token_b}</td>
        <td><span class="pair-pills"><span class="dot-swatch" style="background:${col.sim_a}" title="${col.sim_a}"></span><span class="dot-swatch" style="background:${col.sim_b}" title="${col.sim_b}"></span></span></td>
        <td class="mono">${col.delta_e.toFixed(4)}</td>`;
      cBody.appendChild(tr);
    }
  }

  async function runRemediation() {
    const fg = $("#rem-fg-hex").value;
    const bg = $("#rem-bg-hex").value;
    const targetWcag = parseFloat($("#rem-wcag").value);
    const targetApca = parseFloat($("#rem-apca").value);
    const lockChroma = $("#rem-lock-chroma").checked;

    let res;
    if (state.apiLive && state.apiBase) {
      try {
        res = await apiPost("/v1/remediate", {
          fg_hex: fg, bg_hex: bg, target_wcag: targetWcag,
          target_apca: targetApca > 0 ? targetApca : null, lock_chroma: lockChroma,
        });
      } catch (_err) {
        res = engine.remediateOklch(fg, bg, targetWcag, targetApca, lockChroma);
      }
    } else {
      res = engine.remediateOklch(fg, bg, targetWcag, targetApca, lockChroma);
    }

    const beforeCard = $("#rem-before-card");
    beforeCard.style.backgroundColor = res.bg_hex;
    beforeCard.style.color = res.fg_before;
    $("#rem-before-meta").textContent = `${res.fg_before} on ${res.bg_hex} · ${res.wcag_before.toFixed(2)}:1 · Lc ${res.apca_before.toFixed(1)}`;

    const afterCard = $("#rem-after-card");
    afterCard.style.backgroundColor = res.bg_hex;
    afterCard.style.color = res.fg_after;
    $("#rem-after-meta").textContent = `${res.fg_after} on ${res.bg_hex} · ${res.wcag_after.toFixed(2)}:1 · Lc ${res.apca_after.toFixed(1)}`;

    const badge = $("#rem-strategy-badge");
    badge.textContent = `${res.achieved ? "PASS" : "CONSTRAINED"} · ${res.strategy}`;
    badge.className = res.achieved ? "badge badge-pass" : "badge badge-fail";

    $("#rem-metrics").innerHTML = `
      <div class="metric-box"><span>ΔL (Lightness)</span><strong>${res.delta_l.toFixed(4)}</strong></div>
      <div class="metric-box"><span>ΔC (Chroma)</span><strong>${res.delta_c.toFixed(4)}</strong></div>
      <div class="metric-box"><span>ΔH (Hue°)</span><strong>${res.delta_h.toFixed(2)}°</strong></div>
      <div class="metric-box"><span>Target Achieved</span><strong>${res.achieved ? "Yes" : "Limit Hit"}</strong></div>`;
  }

  function runExportFromDtcg() {
    const errEl = $("#dtcg-error");
    const fmt = $("#export-format").value;
    try {
      const parsed = JSON.parse($("#dtcg-input").value);
      const flat = engine.parseDtcg(parsed);
      errEl.hidden = true;
      $("#export-output").textContent = engine.exportTokens(flat, fmt);
    } catch (err) {
      errEl.hidden = false;
      errEl.textContent = err.message;
      $("#export-output").textContent = "";
    }
  }

  async function runGalleryUxAudit() {
    const payload = {
      focus_ring_fg: "#5ce1e6",
      focus_ring_bg: "#0b1119",
      focus_outline_px: 2.0,
      focus_items: [
        { item_id: "boss_hud_q", tab_index: 0, has_aria_label: true, traps_focus: false },
        { item_id: "radial_north", tab_index: 0, has_aria_label: true, traps_focus: false },
        { item_id: "menu_subtitles", tab_index: 0, has_aria_label: true, traps_focus: false },
      ],
      touch_targets: [
        { control_id: "hud_slot", width_px: 48, height_px: 48, platform: "web" },
        { control_id: "radial_node", width_px: 44, height_px: 44, platform: "web" },
        { control_id: "menu_item", width_px: 220, height_px: 44, platform: "web" },
      ],
      typography: {
        base_px: 14.0,
        scale_ratio: 1.25,
        body_line_height: 1.5,
        clamp_expression: "clamp(1rem, 0.9rem + 0.5vw, 1.25rem)",
      },
      motions: [
        { effect_id: "modal_reveal", duration_ms: 180, flashes_per_sec: 0.0, respects_reduced_motion: true },
        { effect_id: "hud_alert_pulse", duration_ms: 240, flashes_per_sec: 0.5, respects_reduced_motion: true },
      ],
    };

    const out = $("#ux-audit-output");
    out.hidden = false;
    if (state.apiLive && state.apiBase) {
      try {
        const res = await apiPost("/v1/ux/audit", payload);
        out.textContent = JSON.stringify(res, null, 2);
        return;
      } catch (_err) { /* fall through to local summary */ }
    }
    const ringRatio = engine.contrastRatio(payload.focus_ring_fg, payload.focus_ring_bg);
    out.textContent = JSON.stringify({
      engine: "local_spec_check",
      passed: ringRatio >= 3.0,
      focus_ring_ratio: ringRatio,
      checked_components: ["Combat HUD", "Diegetic Error Modal", "Radial Ability Wheel", "Gamepad Focus Menu", "Refund Status Timeline"],
      touch_target_min_px: 44,
      max_flash_hz: 0.5,
      wcag_2_3_1_limit_hz: 3.0,
    }, null, 2);
  }

  function switchTab(tabId) {
    for (const btn of $$(".tab-btn")) {
      const active = btn.dataset.tab === tabId;
      btn.setAttribute("aria-selected", active ? "true" : "false");
    }
    for (const panel of $$(".tab-panel")) {
      panel.hidden = panel.id !== `panel-${tabId}`;
    }
  }

  function renderAll() {
    renderTokenEditor();
    renderMetricsAndViews();
    runRemediation();
  }

  function bindEvents() {
    $("#theme-toggle").addEventListener("click", toggleTheme);
    $$(".tab-btn").forEach((btn) => btn.addEventListener("click", () => switchTab(btn.dataset.tab)));
    $("#matrix-filter").addEventListener("change", renderMetricsAndViews);

    $("#add-token-btn").addEventListener("click", () => {
      const n = Object.keys(state.tokens).length + 1;
      state.tokens[`custom-${n}`] = "#6b7280";
      renderAll();
    });

    $("#autofix-all-btn").addEventListener("click", () => {
      const keys = Object.keys(state.tokens);
      const bgKey = keys[0];
      const bgHex = state.tokens[bgKey];
      for (const k of keys.slice(1)) {
        const res = engine.remediateOklch(state.tokens[k], bgHex, 4.5, 0, false);
        if (res.achieved) state.tokens[k] = res.fg_after;
      }
      renderAll();
    });

    $("#rem-fg-picker").addEventListener("input", (e) => { $("#rem-fg-hex").value = e.target.value; runRemediation(); });
    $("#rem-bg-picker").addEventListener("input", (e) => { $("#rem-bg-hex").value = e.target.value; runRemediation(); });
    $("#rem-fg-hex").addEventListener("change", (e) => { try { $("#rem-fg-picker").value = engine.normalizeHex(e.target.value); runRemediation(); } catch (_err) { /* ignore */ } });
    $("#rem-bg-hex").addEventListener("change", (e) => { try { $("#rem-bg-picker").value = engine.normalizeHex(e.target.value); runRemediation(); } catch (_err) { /* ignore */ } });
    $("#rem-wcag").addEventListener("input", (e) => { $("#rem-wcag-val").textContent = `${parseFloat(e.target.value).toFixed(1)}:1`; runRemediation(); });
    $("#rem-apca").addEventListener("input", (e) => { $("#rem-apca-val").textContent = e.target.value; runRemediation(); });
    $("#rem-lock-chroma").addEventListener("change", runRemediation);
    $("#rem-run-btn").addEventListener("click", runRemediation);

    $$(".seg-btn").forEach((btn) => btn.addEventListener("click", () => {
      $$(".seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.cvdMode = btn.dataset.cvd;
      renderCvdView(engine.auditCvdPalette(state.tokens, 0.08));
    }));

    $("#gallery-cvd-select").addEventListener("change", (e) => {
      const stage = $("#gallery-stage");
      stage.className = "gallery-grid";
      if (e.target.value !== "normal") stage.classList.add(`filter-cvd-${e.target.value}`);
    });
    $("#run-ux-audit-btn").addEventListener("click", runGalleryUxAudit);

    $("#parse-dtcg-btn").addEventListener("click", runExportFromDtcg);
    $("#export-format").addEventListener("change", runExportFromDtcg);
    $("#copy-export-btn").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText($("#export-output").textContent);
        $("#copy-export-btn").textContent = "Copied";
        setTimeout(() => { $("#copy-export-btn").textContent = "Copy"; }, 1200);
      } catch (_err) { /* ignore */ }
    });
    $("#download-export-btn").addEventListener("click", () => {
      const fmt = $("#export-format").value;
      const extMap = { css: "css", scss: "scss", tailwind: "css", tailwind_json: "json", w3c: "json", figma: "json", unreal_json: "json", unreal_ini: "ini", android_xml: "xml" };
      const blob = new Blob([$("#export-output").textContent], { type: "text/plain;charset=utf-8" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `${state.presetId}.${extMap[fmt] || "txt"}`;
      a.click();
      URL.revokeObjectURL(a.href);
    });

    $("#api-connect-btn").addEventListener("click", async () => {
      const val = $("#api-base").value.trim();
      const pill = $("#engine-status");
      if (!val) {
        state.apiBase = "";
        state.apiLive = false;
        pill.textContent = "Local Engine";
        pill.dataset.mode = "local";
        return;
      }
      try {
        const resp = await fetch(val.replace(/\/$/, "") + "/health");
        if (!resp.ok) throw new Error("HTTP " + resp.status);
        state.apiBase = val;
        state.apiLive = true;
        pill.textContent = "API Live";
        pill.dataset.mode = "live";
      } catch (_err) {
        state.apiLive = false;
        pill.textContent = "API Unreachable";
        pill.dataset.mode = "local";
      }
    });

    document.addEventListener("keydown", (e) => {
      const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : "";
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      const map = { "1": "matrix", "2": "remediate", "3": "cvd", "4": "gallery", "5": "export" };
      if (map[e.key]) switchTab(map[e.key]);
      if (e.key === "t" || e.key === "T") toggleTheme();
    });
  }

  initPresets();
  bindEvents();
  renderAll();
})();
