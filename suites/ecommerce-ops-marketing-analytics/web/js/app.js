/* Controller binding all 4 Ops & Growth Dashboard modules. */
(function () {
  "use strict";
  const engine = window.LOCAL_ECOM_OPS;
  const demo = window.ECOM_OPS_DEMO;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  let apiBase = "";
  let apiLive = false;

  function toggleTheme() {
    const meta = document.querySelector('meta[name="color-scheme"]');
    const cur = meta.getAttribute("content");
    const isDark = cur === "dark" || (cur === "light dark" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    const next = isDark ? "light" : "dark";
    meta.setAttribute("content", next);
    try { localStorage.setItem("ecom-ops-scheme", next); } catch (_err) { /* ignore */ }
  }

  function switchTab(id) {
    $$(".tab-btn").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === id ? "true" : "false"));
    $$(".tab-panel").forEach((p) => { p.hidden = p.id !== `panel-${id}`; });
  }

  function initSupport() {
    const tbody = $("#sla-queue-body");
    $("#queue-count").textContent = `${demo.queue.length} tickets`;
    demo.queue.forEach((t) => {
      const sp = engine.slaProb(t.tier, t.age, t.load, t.risk, 3500);
      const tr = document.createElement("tr");
      tr.innerHTML = `<td class="mono">${t.id}</td><td class="mono">${t.intent}</td><td>${t.tier.toUpperCase()}</td><td class="mono">${t.age}h / ${t.sla}h</td><td class="mono">${(sp.prob * 100).toFixed(1)}%</td><td><span class="badge ${sp.escalate ? "badge-fail" : "badge-pass"}">${sp.escalate ? "ESCALATE" : "ON TRACK"}</span></td>`;
      tbody.appendChild(tr);
    });
    const run = () => {
      const tier = $("#tkt-tier").value;
      const val = Number($("#tkt-val").value);
      const age = Number($("#tkt-age").value);
      const body = $("#tkt-body").value;
      const tri = engine.triage(body, tier, val);
      const sp = engine.slaProb(tier, age, 0.9, 0.45, val);
      $("#tkt-result").textContent = JSON.stringify({ ...tri, sla_target_h: sp.sla, breach_probability: sp.prob, escalate: sp.escalate }, null, 2);
    };
    $("#tkt-run-btn").addEventListener("click", run);
    run();
  }

  function initCompliance() {
    const runRefund = () => {
      const reason = $("#rf-reason").value;
      const deliv = Number($("#rf-deliv").value);
      const reqDays = Number($("#rf-req").value);
      const fee = Number($("#rf-fee").value);
      const refused = $("#rf-refused").checked;
      const text = $("#rf-text").value.toLowerCase();
      const viols = [];
      if ((reason === "defective" || reason === "counterfeit") && refused) viols.push(`non_refusal_violation_${reason}`);
      if (reqDays > 7) viols.push(`refund_sla_exceeded_${reqDays}d_gt_7d`);
      if (fee > 5) viols.push(`excessive_cancellation_fee_${fee}pct`);
      if (text.includes("only 1 left! hurry")) viols.push("dark_pattern_false_urgency");
      $("#rf-result").textContent = JSON.stringify({ eligible: reason !== "change_of_mind" || deliv <= 7, sla_compliant: viols.length === 0, violations: viols }, null, 2);
    };
    const runCopy = () => {
      const txt = $("#cp-text").value;
      const pats = [
        ["fake_urgency_timer", "BLOCK", /offer expires in \d+\s*(?:sec|seconds|mins?)|hurry[!\s]+only \d+ left/i],
        ["guaranteed_lowest_price", "BLOCK", /guaranteed lowest price|cheapest anywhere/i],
        ["misleading_discount_anchor", "WARN", /flat\s*(?:8[5-9]|9\d)%\s*off|mrp\s*slashed/i],
        ["hidden_tc_asterisk", "WARN", /free\s+delivery\*|no cost emi\*/i],
      ];
      const ul = $("#cp-violations");
      ul.innerHTML = "";
      let found = 0;
      for (const [id, sev, rx] of pats) {
        const m = rx.exec(txt);
        if (m) {
          found += 1;
          const li = document.createElement("li");
          li.className = `finding-item ${sev === "BLOCK" ? "finding-block" : "finding-warn"}`;
          li.innerHTML = `<strong>[${sev}] ${id}</strong><span>Matched: "${m[0]}"</span>`;
          ul.appendChild(li);
        }
      }
      if (!found) {
        const li = document.createElement("li");
        li.className = "finding-item finding-ok";
        li.textContent = "Copy compliant — zero blocked or warned patterns detected.";
        ul.appendChild(li);
      }
    };
    $("#rf-run-btn").addEventListener("click", runRefund);
    $("#cp-run-btn").addEventListener("click", runCopy);
    runRefund();
    runCopy();
  }

  function initAttr() {
    const renderAttr = () => {
      const model = $("#attr-model").value;
      const res = engine.attribution(demo.journeys, model);
      const wrap = $("#attr-bars");
      wrap.innerHTML = "";
      const entries = Object.entries(res.byCh).sort((a, b) => b[1] - a[1]);
      for (const [ch, val] of entries) {
        const pct = (val / Math.max(1, res.total)) * 100;
        const row = document.createElement("div");
        row.className = "bar-row";
        row.innerHTML = `<div class="bar-top"><span>${ch}</span><span>INR ${val.toFixed(0)} (${pct.toFixed(1)}%)</span></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>`;
        wrap.appendChild(row);
      }
      $("#attr-conservation").textContent = `Total: INR ${res.total.toFixed(2)} · Sum: INR ${res.sum.toFixed(2)} · Conservation error: ${res.err.toExponential(2)}`;
    };
    const renderUe = () => {
      const gross = Number($("#ue-gross").value);
      const ref = Number($("#ue-ref").value);
      const cogs = Number($("#ue-cogs").value);
      const ship = Number($("#ue-ship").value);
      const mkt = Number($("#ue-mkt").value);
      const cust = Math.max(1, Number($("#ue-cust").value));
      const net = gross - ref;
      const cm1 = net - cogs;
      const cm2 = cm1 - ship;
      const cm3 = cm2 - mkt;
      const cac = mkt / cust;
      const ltv = (cm2 / cust) * 2.2;
      $("#ue-metrics").innerHTML = `
        <div class="metric-box"><span>Net Revenue</span><strong>₹${net.toLocaleString()}</strong></div>
        <div class="metric-box"><span>CM1</span><strong>₹${cm1.toLocaleString()}</strong></div>
        <div class="metric-box"><span>CM2</span><strong>₹${cm2.toLocaleString()}</strong></div>
        <div class="metric-box"><span>CM3</span><strong>₹${cm3.toLocaleString()}</strong></div>
        <div class="metric-box"><span>CAC</span><strong>₹${cac.toFixed(0)}</strong></div>
        <div class="metric-box"><span>LTV / CAC</span><strong>${cac > 0 ? (ltv / cac).toFixed(2) : "—"}×</strong></div>`;
    };
    $("#attr-model").addEventListener("change", renderAttr);
    ["#ue-gross", "#ue-ref", "#ue-cogs", "#ue-ship", "#ue-mkt", "#ue-cust"].forEach((id) => $(id).addEventListener("input", renderUe));
    renderAttr();
    renderUe();
  }

  function initAb() {
    const run = () => {
      const res = engine.abAnalyze(Number($("#ab-cv").value), Number($("#ab-cc").value), Number($("#ab-tv").value), Number($("#ab-tc").value));
      $("#ab-results").innerHTML = `
        <div class="metric-box"><span>Control Rate</span><strong>${(res.pc * 100).toFixed(2)}%</strong></div>
        <div class="metric-box"><span>Treatment Rate</span><strong>${(res.pt * 100).toFixed(2)}%</strong></div>
        <div class="metric-box"><span>Relative Lift</span><strong>${(res.lift * 100).toFixed(1)}%</strong></div>
        <div class="metric-box"><span>p-value (z=${res.z.toFixed(2)})</span><strong>${res.pVal.toFixed(4)}</strong></div>
        <div class="metric-box"><span>SRM χ²</span><strong>${res.chi2.toFixed(2)}</strong></div>
        <div class="metric-box"><span>SRM Alert</span><strong>${res.srm ? "MISMATCH" : "Balanced"}</strong></div>`;
    };
    $("#ab-run-btn").addEventListener("click", run);
    run();

    const cols = ["cohort", "m0", "m1", "m2", "m3", "m4"];
    const tbl = document.createElement("table");
    tbl.className = "data-table";
    tbl.innerHTML = "<thead><tr><th>Cohort</th><th>M0</th><th>M1</th><th>M2</th><th>M3</th><th>M4</th></tr></thead>";
    const tb = document.createElement("tbody");
    demo.cohorts.forEach((row) => {
      const tr = document.createElement("tr");
      cols.forEach((c) => {
        const td = document.createElement("td");
        if (c === "cohort") { td.className = "mono"; td.textContent = row[c]; }
        else if (row[c] === null) { td.textContent = "—"; td.className = "muted"; }
        else { td.className = "heat-cell"; td.textContent = `${row[c]}%`; td.style.background = `rgba(92, 225, 230, ${0.08 + row[c] / 250})`; }
        tr.appendChild(td);
      });
      tb.appendChild(tr);
    });
    tbl.appendChild(tb);
    $("#cohort-table-wrap").appendChild(tbl);
  }

  $("#theme-toggle").addEventListener("click", toggleTheme);
  $$(".tab-btn").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
  $("#api-connect-btn").addEventListener("click", async () => {
    const url = $("#api-base").value.trim();
    const pill = $("#engine-status");
    if (!url) { apiBase = ""; apiLive = false; pill.textContent = "Local Engine"; pill.dataset.mode = "local"; return; }
    try {
      const r = await fetch(url.replace(/\/$/, "") + "/health");
      if (!r.ok) throw new Error();
      apiBase = url; apiLive = true; pill.textContent = "API Live"; pill.dataset.mode = "live";
    } catch (_err) {
      apiLive = false; pill.textContent = "API Unreachable"; pill.dataset.mode = "local";
    }
    void apiBase; void apiLive;
  });

  initSupport();
  initCompliance();
  initAttr();
  initAb();
})();
