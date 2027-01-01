/* ==========================================================================
   demo-shell.js — Injects unified EXAMPLE header, live telemetry, and footer
   for every standalone live demo page (demos/<id>.html).
   ========================================================================== */
(() => {
  'use strict';

  function initDemoShell() {
    const id = document.body.dataset.demoId || 'demo';
    const domain = document.body.dataset.demoDomain || 'EXAMPLE';
    const title = document.body.dataset.demoTitle || document.title;

    const topbar = document.createElement('header');
    topbar.className = 'demo-topbar';
    topbar.innerHTML = `
      <div class="demo-topbar-left">
        <span class="demo-badge">EXAMPLE DEMO · ${id.toUpperCase()}</span>
        <span class="demo-badge demo-badge--cyan">${domain}</span>
        <a class="demo-nav-btn" href="../index.html#vault">← Back to Portfolio</a>
      </div>
      <div class="demo-topbar-right">
        <span id="demo-clock" style="font-family:var(--font-mono);font-size:0.7rem;color:var(--ink-stone)">--:--:-- IST</span>
        <a class="demo-nav-btn demo-nav-btn--brass" href="../repo.html?id=${encodeURIComponent(id)}">Repository →</a>
        <a class="demo-nav-btn" href="../downloads/${encodeURIComponent(id)}.zip" download>ZIP ↓</a>
      </div>
    `;
    document.body.prepend(topbar);

    const footer = document.createElement('footer');
    footer.className = 'demo-footer';
    footer.innerHTML = `
      <span>EXAMPLE PORTFOLIO — Shaikh Tanzeel Hussain (Template) · Standalone build: ${id.toUpperCase()} — ${title}</span>
      <span>Illustrative sample data &amp; original working demo code · No real company credentials implied</span>
    `;
    document.body.append(footer);

    const clockEl = document.getElementById('demo-clock');
    const tick = () => {
      try {
        const fmt = new Intl.DateTimeFormat('en-IN', {
          timeZone: 'Asia/Kolkata',
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
          hour12: false,
        });
        if (clockEl) clockEl.textContent = `${fmt.format(new Date())} IST`;
      } catch {
        if (clockEl) clockEl.textContent = new Date().toTimeString().slice(0, 8);
      }
    };
    tick();
    setInterval(tick, 1000);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initDemoShell);
  } else {
    initDemoShell();
  }
})();
