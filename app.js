/* ==========================================================================
   app.js — Main Hub Interactivity for Shaikh Tanzeel Hussain (EXAMPLE)
   Handles: mobile nav, Role Fit cards, 51-proof search/filter, inline
   micro1 Workbench, Niagara Mini-Lab, 40-case Matrix, 5-role Deck,
   Skills & Credentials, Scroll Reveals & Native Dialog fallback.
   ========================================================================== */
(() => {
  'use strict';

  const D = window.PORTFOLIO_DATA;
  if (!D) return;

  const esc = (s) =>
    String(s)
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#39;');

  // 1. Mobile Navigation Toggle
  function initNav() {
    const toggle = document.getElementById('nav-toggle');
    const links = document.getElementById('nav-links');
    if (!toggle || !links) return;
    toggle.addEventListener('click', () => {
      const open = links.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', String(open));
    });
    links.querySelectorAll('a').forEach((a) => {
      a.addEventListener('click', () => {
        links.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // 2. Role Fit Spotlight Rendering
  function renderRoleFit() {
    const map = [
      ['fit-scope-list', D.roleFit.scope],
      ['fit-req-list', D.roleFit.required],
      ['fit-pref-list', D.roleFit.preferred],
    ];
    map.forEach(([id, items]) => {
      const ul = document.getElementById(id);
      if (!ul) return;
      ul.innerHTML = items
        .map(
          (item) => `
          <li>
            <span class="fit-check" aria-hidden="true">✓</span>
            <span>${esc(item.text)}<span class="fit-evidence">Proof: ${esc(item.ref)} (Example)</span></span>
          </li>`
        )
        .join('');
    });
  }

  // 3. Domain Showcase Plates
  function renderDomainPlates() {
    const wrap = document.getElementById('domain-plates');
    if (!wrap) return;
    const doms = D.domains.filter((d) => d.id !== 'all');
    wrap.innerHTML = doms
      .map(
        (d) => `
        <button type="button" class="domain-plate-card" data-jump-domain="${esc(d.id)}">
          <div class="domain-plate-media">
            <img src="${esc(d.plate)}" alt="${esc(d.label)} dark fantasy showcase plate" loading="lazy">
          </div>
          <div class="domain-plate-body">
            <span class="domain-plate-code">EXAMPLE · ${esc(d.shortLabel)} · ${d.count} PROOFS</span>
            <span class="domain-plate-title">${esc(d.label)}</span>
            <span class="domain-plate-sub">${esc(d.desc)}</span>
          </div>
        </button>`
      )
      .join('');

    wrap.querySelectorAll('[data-jump-domain]').forEach((btn) => {
      btn.addEventListener('click', () => {
        setFilter(btn.dataset.jumpDomain);
        const vault = document.getElementById('vault');
        if (vault) vault.scrollIntoView({ behavior: 'smooth' });
      });
    });
  }

  // 4. 51-Proof Vault Filtering & Search
  let activeDomain = 'all';
  let searchQuery = '';

  function renderProofFilters() {
    const wrap = document.getElementById('vault-filters');
    if (!wrap) return;
    wrap.innerHTML = D.domains
      .map(
        (d) => `
        <button type="button" class="filter-btn" data-filter="${esc(d.id)}" aria-pressed="${d.id === activeDomain}">
          ${esc(d.label)} (${d.count})
        </button>`
      )
      .join('');
    wrap.querySelectorAll('[data-filter]').forEach((btn) => {
      btn.addEventListener('click', () => setFilter(btn.dataset.filter));
    });
  }

  function setFilter(domainId) {
    activeDomain = domainId;
    document.querySelectorAll('[data-filter]').forEach((b) => {
      b.setAttribute('aria-pressed', String(b.dataset.filter === activeDomain));
    });
    renderProofGrid();
  }

  function renderProofGrid() {
    const grid = document.getElementById('proof-grid');
    const status = document.getElementById('vault-status');
    if (!grid) return;
    const q = searchQuery.trim().toLowerCase();
    const list = D.proofs.filter((p) => {
      if (activeDomain !== 'all' && p.domain !== activeDomain) return false;
      if (!q) return true;
      return (
        p.id.toLowerCase().includes(q) ||
        p.title.toLowerCase().includes(q) ||
        p.summary.toLowerCase().includes(q) ||
        p.domainLabel.toLowerCase().includes(q) ||
        p.tags.some((t) => t.toLowerCase().includes(q))
      );
    });

    if (status) {
      status.textContent = `Showing ${list.length} of ${D.proofs.length} standalone EXAMPLE proofs${activeDomain === 'all' ? '' : ' in ' + activeDomain.toUpperCase()}${q ? ' matching "' + searchQuery.trim() + '"' : ''}.`;
    }

    if (!list.length) {
      grid.innerHTML = `<div class="proof-empty">No example proofs match "${esc(searchQuery.trim())}". Try clearing your search or switching domain filters.</div>`;
      return;
    }

    grid.innerHTML = list
      .map(
        (p) => `
        <article class="proof-card" data-proof-id="${esc(p.id)}">
          <div class="proof-card-top">
            <span class="proof-id">${esc(p.id)} · ${esc(p.domainLabel)}</span>
            <span class="example-stamp example-stamp--subtle">EXAMPLE</span>
          </div>
          <h3 class="proof-card-title">${esc(p.title)}</h3>
          <p class="proof-card-summary">${esc(p.summary)}</p>
          <div class="proof-card-metric">${esc(p.metric)}</div>
          <div class="proof-tags">${p.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>
          <div class="proof-actions">
            <a class="btn btn--primary" href="demos/${esc(p.id)}.html">Live Demo →</a>
            <a class="btn btn--ghost" href="repo.html?id=${encodeURIComponent(p.id)}">Repository →</a>
          </div>
        </article>`
      )
      .join('');
  }

  function initSearch() {
    const inp = document.getElementById('vault-search');
    if (!inp) return;
    inp.addEventListener('input', () => {
      searchQuery = inp.value;
      renderProofGrid();
    });
  }

  // 5. Inline micro1-Style AI C++ Workbench
  let wbIndex = 0;
  function renderWorkbench() {
    const tabs = document.getElementById('wb-inline-tabs');
    const promptEl = document.getElementById('wb-inline-prompt');
    const codeEl = document.getElementById('wb-inline-code');
    const choicesEl = document.getElementById('wb-inline-choices');
    const rubricEl = document.getElementById('wb-inline-rubric');
    if (!tabs || !promptEl || !codeEl || !choicesEl || !rubricEl) return;

    tabs.innerHTML = D.workbenchCases
      .map(
        (c, i) => `
        <button type="button" class="tab-btn" role="tab" aria-selected="${i === wbIndex}" data-wb="${i}">
          ${esc(c.label)}
        </button>`
      )
      .join('');
    tabs.querySelectorAll('[data-wb]').forEach((b) => {
      b.addEventListener('click', () => {
        wbIndex = Number(b.dataset.wb);
        renderWorkbench();
      });
    });

    const cur = D.workbenchCases[wbIndex];
    promptEl.textContent = `[${cur.severity} · EXAMPLE] ${cur.prompt}`;
    codeEl.textContent = cur.code;
    rubricEl.hidden = true;
    rubricEl.textContent = '';

    choicesEl.innerHTML = cur.options
      .map(
        (opt) => `
        <button type="button" class="choice-btn" data-ok="${opt.ok ? '1' : '0'}">${esc(opt.text)}</button>`
      )
      .join('');
    choicesEl.querySelectorAll('[data-ok]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const ok = btn.dataset.ok === '1';
        choicesEl.querySelectorAll('.choice-btn').forEach((b) => b.classList.remove('is-correct', 'is-wrong'));
        btn.classList.add(ok ? 'is-correct' : 'is-wrong');
        rubricEl.hidden = false;
        rubricEl.innerHTML = `<strong>${ok ? 'Correct Evaluation — ' : 'Review Calibration — '}</strong>${esc(cur.rubric)}`;
      });
    });
  }

  // 6. Inline Niagara Mini-Lab (Off-screen paused!)
  function initNiagaraMini() {
    const canvas = document.getElementById('mini-niagara-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const rateEl = document.getElementById('mn-rate');
    const turbEl = document.getElementById('mn-turb');
    const rampEl = document.getElementById('mn-ramp');
    const countEl = document.getElementById('mn-count');
    const drawsEl = document.getElementById('mn-draws');
    const overEl = document.getElementById('mn-over');
    const rateLbl = document.getElementById('mn-rate-lbl');
    const turbLbl = document.getElementById('mn-turb-lbl');

    const RAMPS = {
      ember: ['#fff0cc', '#f5c878', '#ff6b35'],
      glacier: ['#ffffff', '#9ff2f5', '#5ce1e6'],
      aether: ['#f6f1e7', '#5ce1e6', '#e8b86d'],
    };

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let particles = [];
    let visible = false;
    let raf = null;
    let t = 0;

    function addParticle() {
      const cols = RAMPS[rampEl.value] || RAMPS.ember;
      const a = -Math.PI / 2 + (Math.random() - 0.5) * 1.1;
      const s = 1.2 + Math.random() * 2.2;
      particles.push({
        x: canvas.width * 0.5 + (Math.random() - 0.5) * 44,
        y: canvas.height * 0.78,
        vx: Math.cos(a) * s,
        vy: Math.sin(a) * s,
        life: 1,
        decay: 0.014 + Math.random() * 0.015,
        r: 2 + Math.random() * 3.2,
        c: cols[Math.floor(Math.random() * cols.length)],
      });
    }

    function tick() {
      t += 0.03;
      const rate = Number(rateEl.value);
      const turb = Number(turbEl.value) / 100;
      rateLbl.textContent = String(rate);
      turbLbl.textContent = turb.toFixed(2);

      for (let i = 0; i < rate && particles.length < 360; i++) addParticle();
      ctx.fillStyle = 'rgba(4,7,11,0.24)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      for (let i = particles.length - 1; i >= 0; i--) {
        const p = particles[i];
        p.vx += Math.sin(p.y * 0.03 + t * 2.2) * turb * 0.35;
        p.vy -= 0.02;
        p.x += p.vx;
        p.y += p.vy;
        p.life -= p.decay;
        if (p.life <= 0) {
          particles.splice(i, 1);
          continue;
        }
        ctx.globalAlpha = p.life;
        ctx.fillStyle = p.c;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * p.life, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      countEl.textContent = String(particles.length);
      drawsEl.textContent = particles.length > 260 ? '2' : '1';
      overEl.textContent = ((particles.length * 144) / (canvas.width * canvas.height)).toFixed(2) + 'x';

      if (visible && !reduced) raf = requestAnimationFrame(tick);
      else raf = null;
    }

    // Seed once so static / reduced-motion view looks vivid
    for (let i = 0; i < 60; i++) addParticle();
    tick();

    const obs = new IntersectionObserver(
      (entries) => {
        visible = entries.some((e) => e.isIntersecting);
        if (visible && !reduced && !raf) raf = requestAnimationFrame(tick);
        if (!visible && raf) {
          cancelAnimationFrame(raf);
          raf = null;
        }
      },
      { threshold: 0.05 }
    );
    obs.observe(canvas);
  }

  // 7. Inline 40-Case Synthetic Regression Matrix
  function renderMatrix() {
    const grid = document.getElementById('matrix-inline-grid');
    const info = document.getElementById('matrix-inline-info');
    if (!grid || !info) return;
    grid.innerHTML = D.matrixCases
      .map(
        (m) => `
        <button type="button" class="matrix-cell ${m.status === 'flagged' ? 'matrix-cell--flag' : 'matrix-cell--pass'}"
          data-mc="${m.id}" aria-pressed="${m.id === 3}" aria-label="${esc(m.code)} ${esc(m.status)}">
          ${String(m.id).padStart(2, '0')}
        </button>`
      )
      .join('');

    const selectCase = (id) => {
      const m = D.matrixCases.find((x) => x.id === id);
      if (!m) return;
      grid.querySelectorAll('[data-mc]').forEach((b) => {
        b.setAttribute('aria-pressed', String(Number(b.dataset.mc) === id));
      });
      info.innerHTML = `<strong>${esc(m.code)} · ${m.status === 'flagged' ? 'PLANTED BUG FLAGGED' : 'PASSED'} · ${esc(m.category)}</strong> — ${esc(m.detail)}`;
    };

    grid.querySelectorAll('[data-mc]').forEach((b) => {
      b.addEventListener('click', () => selectCase(Number(b.dataset.mc)));
    });
    selectCase(3);
  }

  // 8. 2-Column Fictional Experience Role Deck
  let expIdx = 0;
  function renderExpDeck() {
    const tabs = document.getElementById('exp-tabs');
    const detail = document.getElementById('exp-detail');
    if (!tabs || !detail) return;

    tabs.innerHTML = D.experiences
      .map(
        (e, i) => `
        <button type="button" class="exp-tab" role="tab" aria-selected="${i === expIdx}" data-exp="${i}">
          <span class="exp-tab-studio">${esc(e.studio)}</span>
          <span class="exp-tab-role">${esc(e.role)}</span>
          <span class="exp-tab-date">${esc(e.dates)}</span>
        </button>`
      )
      .join('');
    tabs.querySelectorAll('[data-exp]').forEach((b) => {
      b.addEventListener('click', () => {
        expIdx = Number(b.dataset.exp);
        renderExpDeck();
      });
    });

    const cur = D.experiences[expIdx];
    detail.innerHTML = `
      <div class="exp-detail-head">
        <div>
          <h3>${esc(cur.studio)}</h3>
          <div class="exp-detail-meta">${esc(cur.role)} · ${esc(cur.dates)}</div>
        </div>
        <span class="example-stamp example-stamp--cyan">RESUME PDF</span>
      </div>
      <p style="margin:0 0 14px;color:var(--ink-stone);font-size:0.9rem;">${esc(cur.summary)}</p>
      <ul class="exp-bullets">
        ${cur.bullets.map((b) => `<li>${esc(b)}</li>`).join('')}
      </ul>
      <div class="decision-box">
        <div class="decision-box-title">
          <span>Try an Example Decision (Interactive Review Sample)</span>
          <button type="button" class="btn btn--sm btn--cyan" id="exp-reveal-btn" aria-expanded="false">Reveal Review →</button>
        </div>
        <p class="decision-prompt">${esc(cur.decisionPrompt)}</p>
        <div class="decision-answer" id="exp-answer" hidden>${esc(cur.decisionAnswer)}</div>
      </div>
    `;

    const rBtn = document.getElementById('exp-reveal-btn');
    const ans = document.getElementById('exp-answer');
    if (rBtn && ans) {
      rBtn.addEventListener('click', () => {
        const show = ans.hidden;
        ans.hidden = !show;
        rBtn.setAttribute('aria-expanded', String(show));
        rBtn.textContent = show ? 'Hide Review' : 'Reveal Review →';
      });
    }
  }

  // 9. Skills & Credentials
  function renderSkills() {
    const grid = document.getElementById('skills-grid');
    if (!grid) return;
    grid.innerHTML = D.skills
      .map(
        (s) => {
          const isShowcase = s.group.toLowerCase().includes('example');
          return `
        <article class="panel skill-card">
          <h3><span>${esc(s.group)}</span><span class="example-stamp ${isShowcase ? 'example-stamp--subtle' : 'example-stamp--cyan'}">${isShowcase ? 'EXAMPLE BUILD' : 'RESUME'}</span></h3>
          <p>${esc(s.desc)}</p>
          <div class="skill-tags">${s.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>
        </article>`;
        }
      )
      .join('');
  }

  function renderCredentials() {
    const fill = (id, list) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.innerHTML = list
        .map(
          (item) => `
          <li class="cred-item">
            <strong>${esc(item.title)}</strong>
            <span>${esc(item.org)}</span>
            <small>${esc(item.date)}</small>
          </li>`
        )
        .join('');
    };
    fill('cred-edu', D.credentials.education);
    fill('cred-cert', D.credentials.certifications);
    fill('cred-award', D.credentials.awards);
  }

  // 10. Scroll Reveals
  function initReveals() {
    const els = document.querySelectorAll('.reveal');
    if (!els.length) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      els.forEach((el) => el.classList.add('is-visible'));
      return;
    }
    const obs = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add('is-visible');
            obs.unobserve(e.target);
          }
        });
      },
      { threshold: 0.08 }
    );
    els.forEach((el) => obs.observe(el));
  }

  // 11. Native <dialog> Light-Dismiss & Invoker Fallback (older browsers / Safari)
  function initDialogFallback() {
    if (!('commandForElement' in HTMLButtonElement.prototype)) {
      const openBtn = document.getElementById('open-about-btn');
      const dlg = document.getElementById('about-dialog');
      if (openBtn && dlg) {
        openBtn.addEventListener('click', () => dlg.showModal());
      }
    }
    if ('closedBy' in HTMLDialogElement.prototype) return;
    const outside = (e, dialog) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    for (const dialog of document.querySelectorAll('dialog[closedby="any"]')) {
      let pressedOutside = false;
      dialog.addEventListener('pointerdown', (e) => {
        pressedOutside = outside(e, dialog);
      });
      dialog.addEventListener('pointerup', (e) => {
        if (pressedOutside && outside(e, dialog)) dialog.close();
      });
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    initNav();
    renderRoleFit();
    renderDomainPlates();
    renderProofFilters();
    renderProofGrid();
    initSearch();
    renderWorkbench();
    initNiagaraMini();
    renderMatrix();
    renderExpDeck();
    renderSkills();
    renderCredentials();
    initReveals();
    initDialogFallback();
  });
})();
