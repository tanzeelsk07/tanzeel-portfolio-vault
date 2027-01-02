/* Client controller for the Precision Technical Editorial root portfolio site. */
(() => {
  const cfg = window.PORTFOLIO_CONFIG || { githubRepoBaseUrl: "https://github.com/tanzeelsk07/tanzeel-portfolio-vault/tree/main" };
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // Theme toggle wired to <meta name="color-scheme">
  const themeBtn = $("theme-toggle");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const meta = document.querySelector('meta[name="color-scheme"]');
      const osDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
      const renderedDark = meta.content === "dark" || (meta.content === "light dark" && osDark);
      const next = renderedDark ? "light" : "dark";
      if ((next === "dark") === osDark) {
        meta.content = "light dark";
        try { localStorage.removeItem("color-scheme"); } catch (_) {}
      } else {
        meta.content = next;
        try { localStorage.setItem("color-scheme", next); } catch (_) {}
      }
    });
  }

  // Mobile nav drawer
  const navToggle = $("nav-toggle");
  const navLinks = $("nav-links");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", () => {
      const open = navLinks.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
    });
  }

  const EXPERIENCE = [
    {
      id: "turing",
      org: "Turing",
      role: "Software Engineer & Coding AI Trainer",
      period: "Apr – Nov 2026 (8 mo) · Remote contract",
      bullets: [
        "Authored 120 Python and SQL coding challenges with reference solutions and adversarial edge cases (empty inputs, duplicate rows, missing values).",
        "Ran regression comparisons across model versions using pytest, isolating 17 missing-value regressions for the repeatable evaluation suite.",
      ],
    },
    {
      id: "imerit",
      org: "iMerit",
      role: "UI/UX AI Trainer",
      period: "Aug 2025 – Mar 2026 (8 mo) · Part-time, Pune",
      bullets: [
        "Evaluated 180 AI-generated mobile screens in Figma for label clarity, WCAG contrast, navigation flow, and actionable error states.",
        "Built paired payment-error examples separating vague error repeats from clear next-step guidance.",
      ],
    },
    {
      id: "scale",
      org: "Scale AI",
      role: "Product Operations Intern (Finance AI)",
      period: "Jun – Jul 2025 (2 mo) · Pune",
      bullets: [
        "Reconciled 300 sample payment records against bank settlements, flagging 12 root-cause mismatches for finance operations.",
        "Converted the 12 mismatches into labeled evaluation cases catching pending-refund vs. completed-payment hallucinations.",
      ],
    },
    {
      id: "surge",
      org: "Surge AI",
      role: "Legal AI Trainer",
      period: "Sep 2024 – May 2025 (9 mo) · Part-time, Remote",
      bullets: [
        "Annotated 95 sample agreements for deadlines, cancellation clauses, and exceptions with clause-level citation links.",
        "Flagged missing exceptions in summaries and authored abstention cases where no statutory or contractual deadline is stated.",
      ],
    },
    {
      id: "appen",
      org: "Appen",
      role: "AI Data Annotator",
      period: "Dec 2023 – Aug 2024 (9 mo) · Part-time, Remote",
      bullets: [
        "Labeled 600 English and Hindi customer support queries covering UPI transfers, refunds, and duplicate debits with rationale notes.",
        "Deduplicated prompt splits with Python and documented 24 ambiguous cases for consensus adjudication.",
      ],
    },
  ];

  const ALL_DOMAINS = [
    "Software Engineering",
    "Web & API Development",
    "Databases",
    "AI Training & Evaluation",
    "Coding AI Training",
    "Software Testing & QA",
    "Generative AI & LLMs",
    "Cloud Computing & DevOps",
    "UI/UX Design & Accessibility",
    "Finance, Payments & Fintech",
    "Legal, Contracts & Consumer Rights",
    "Data Quality & Analytics",
    "Data Annotation",
    "Multilingual NLP (EN / HI / MR)",
    "Customer Support & E-Commerce",
    "Business & Marketing",
    "Unreal Engine 5 & Game Development",
  ];

  let catalog = [];
  let activeDomain = "All";

  function renderProjects() {
    const grid = $("project-grid");
    const countLabel = $("project-count-label");
    if (!grid) return;
    const q = ($("project-search")?.value || "").trim().toLowerCase();
    const filtered = catalog.filter((p) => {
      const domOk = activeDomain === "All" || p.domains.includes(activeDomain);
      const qOk = !q || `${p.name} ${p.headline} ${p.domains.join(" ")} ${p.metrics.map((m) => m.value).join(" ")}`.toLowerCase().includes(q);
      return domOk && qOk;
    });
    countLabel.textContent = `Showing ${filtered.length} of ${catalog.length}`;
    grid.innerHTML = filtered.map((p) => `
      <article class="project-card">
        <div class="project-card-head">
          <div>
            <span class="badge ${p.kind.includes("Flagship") ? "badge-accent" : ""}">${esc(p.kind)}</span>
            <h3>${esc(p.name)}</h3>
          </div>
          <span class="badge badge-ok">${p.coverage_pct.toFixed(1)}% cov</span>
        </div>
        <p>${esc(p.headline)}</p>
        <div class="metric-row">
          ${p.metrics.map((m) => `<div class="metric-cell"><small>${esc(m.label)}</small><strong>${esc(m.value)}</strong></div>`).join("")}
        </div>
        <div class="tag-row">
          ${p.domains.slice(0, 4).map((d) => `<span class="tag">${esc(d)}</span>`).join("")}
          ${p.domains.length > 4 ? `<span class="tag">+${p.domains.length - 4}</span>` : ""}
        </div>
        <div class="card-actions">
          <a class="btn btn-primary btn-sm" href="${esc(p.workbench)}">Launch Workbench →</a>
          <a class="btn btn-secondary btn-sm" href="/repo?id=${encodeURIComponent(p.slug)}">Explore Source</a>
          <a class="btn btn-secondary btn-sm" href="${esc(cfg.githubRepoBaseUrl)}/${esc(p.dir)}" rel="noopener">GitHub ↗</a>
        </div>
      </article>`).join("") || `<p class="lead">No platforms match “${esc(q)}”.</p>`;
  }

  function renderFilters() {
    const wrap = $("domain-filters");
    if (!wrap) return;
    const pills = ["All", "Generative AI & LLMs", "AI Training & Evaluation", "Finance, Payments & Fintech", "Legal, Contracts & Consumer Rights", "UI/UX Design & Accessibility", "Multilingual NLP (EN / HI / MR)", "Unreal Engine 5 & Game Development", "Customer Support & E-Commerce"];
    wrap.innerHTML = pills.map((d) => `<button type="button" class="pill-btn" data-domain="${esc(d)}" aria-pressed="${d === activeDomain}">${esc(d)}</button>`).join("");
    wrap.querySelectorAll("button").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeDomain = btn.dataset.domain;
        wrap.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
        renderProjects();
      });
    });
  }

  function renderDomainMatrix() {
    const tbody = $("domain-matrix")?.querySelector("tbody");
    if (!tbody) return;
    tbody.innerHTML = ALL_DOMAINS.map((dom, idx) => {
      const matches = catalog.filter((p) => p.domains.includes(dom));
      const links = matches.map((p) => `<a class="tag" style="text-decoration:none" href="${esc(p.workbench)}">${esc(p.name)}</a>`).join(" ");
      return `<tr><td class="mono">${String(idx + 1).padStart(2, "0")}</td><td><strong>${esc(dom)}</strong></td><td><div class="tag-row">${links}</div></td></tr>`;
    }).join("");
  }

  function renderExperience() {
    const tabsEl = $("exp-tabs");
    const panelEl = $("exp-panel");
    if (!tabsEl || !panelEl) return;
    const select = (item) => {
      tabsEl.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.id === item.id)));
      panelEl.innerHTML = `
        <div class="badge badge-accent">${esc(item.period)}</div>
        <h3 style="margin:10px 0 2px;font-size:19px;">${esc(item.org)}</h3>
        <div style="color:var(--text-secondary);font-weight:500;">${esc(item.role)}</div>
        <ul>${item.bullets.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>`;
    };
    tabsEl.innerHTML = EXPERIENCE.map((e, i) => `<button type="button" class="exp-tab" role="tab" data-id="${esc(e.id)}" aria-selected="${i === 0}"><strong>${esc(e.org)}</strong><small>${esc(e.period.split("·")[0].trim())}</small></button>`).join("");
    tabsEl.querySelectorAll("button").forEach((btn, i) => btn.addEventListener("click", () => select(EXPERIENCE[i])));
    select(EXPERIENCE[0]);
  }

  async function init() {
    renderExperience();
    renderFilters();
    $("project-search")?.addEventListener("input", renderProjects);
    try {
      const res = await fetch("/data/projects/catalog.json");
      const data = await res.json();
      catalog = data.projects || [];
    } catch (_) {
      catalog = [];
    }
    renderProjects();
    renderDomainMatrix();
  }

  init();
})();
