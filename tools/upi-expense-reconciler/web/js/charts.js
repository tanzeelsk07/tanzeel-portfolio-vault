/* Lightweight accessible SVG bar chart renderers (zero external CDN deps) */
window.UpiCharts = (() => {
  'use strict';

  function esc(s) {
    return String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
  }

  function renderBarChart(svgEl, entries, opts = {}) {
    if (!svgEl) return;
    const w = 520;
    const h = 185;
    svgEl.setAttribute('viewBox', `0 0 ${w} ${h}`);
    if (!entries.length) {
      svgEl.innerHTML = `<text x="${w / 2}" y="${h / 2}" text-anchor="middle" fill="currentColor" opacity="0.55" font-size="12">No data available</text>`;
      return;
    }
    const maxVal = Math.max(1, ...entries.map(([, v]) => Math.abs(v)));
    const padL = 42;
    const padB = 34;
    const padT = 18;
    const plotW = w - padL - 16;
    const plotH = h - padT - padB;
    const gap = 10;
    const barW = Math.max(18, (plotW - gap * (entries.length - 1)) / entries.length);
    const fill = opts.color || 'var(--accent)';
    const fmt = opts.formatter || ((v) => String(v));

    const parts = [
      `<line x1="${padL}" y1="${padT + plotH}" x2="${w - 16}" y2="${padT + plotH}" stroke="var(--line-strong)" stroke-width="1"/>`,
    ];
    entries.forEach(([label, val], idx) => {
      const x = padL + idx * (barW + gap);
      const bh = Math.max(2, (Math.abs(val) / maxVal) * plotH);
      const y = padT + plotH - bh;
      const shortLabel = label.length > 10 ? `${label.slice(0, 9)}…` : label;
      parts.push(
        `<g><title>${esc(label)}: ${esc(fmt(val))}</title>` +
          `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="2" fill="${fill}" opacity="0.88"/>` +
          `<text x="${(x + barW / 2).toFixed(1)}" y="${(y - 5).toFixed(1)}" text-anchor="middle" font-size="10" font-family="JetBrains Mono, monospace" fill="var(--ink-secondary)">${esc(fmt(val))}</text>` +
          `<text x="${(x + barW / 2).toFixed(1)}" y="${h - 14}" text-anchor="middle" font-size="10" font-family="JetBrains Mono, monospace" fill="var(--ink-muted)">${esc(shortLabel)}</text></g>`
      );
    });
    svgEl.innerHTML = parts.join('');
  }

  return { renderBarChart };
})();
