/* ==========================================================================
   vfx.js — Real-Time Runic Astrolabe, Ember Sparks & Shockwave Engine
   Respects prefers-reduced-motion, manual Pause/Play, and off-screen culling.
   ========================================================================== */
(() => {
  'use strict';

  const PRESETS = {
    ember: {
      name: 'Ember Forge',
      brass: '#e8b86d',
      brassBright: '#f5c878',
      primary: '#ff6b35',
      secondary: '#5ce1e6',
      coreGlow: 'rgba(255, 107, 53, 0.22)',
      ringGlow: 'rgba(232, 184, 109, 0.16)',
      sparkColors: ['#ff6b35', '#f5c878', '#ffd89b', '#ff9b54'],
      moteColor: 'rgba(232, 184, 109, 0.55)',
    },
    glacier: {
      name: 'Glacier Rift',
      brass: '#b9d4df',
      brassBright: '#d6f5ff',
      primary: '#5ce1e6',
      secondary: '#e8b86d',
      coreGlow: 'rgba(92, 225, 230, 0.22)',
      ringGlow: 'rgba(92, 225, 230, 0.14)',
      sparkColors: ['#5ce1e6', '#9ff2f5', '#d9fbff', '#e8b86d'],
      moteColor: 'rgba(130, 230, 236, 0.55)',
    },
    aether: {
      name: 'Aether Storm',
      brass: '#e8b86d',
      brassBright: '#fff1cc',
      primary: '#5ce1e6',
      secondary: '#ff6b35',
      coreGlow: 'rgba(232, 184, 109, 0.20)',
      ringGlow: 'rgba(92, 225, 230, 0.16)',
      sparkColors: ['#5ce1e6', '#f5c878', '#ff6b35', '#f6f1e7'],
      moteColor: 'rgba(246, 241, 231, 0.48)',
    },
  };

  function initHeroVfx() {
    const canvas = document.getElementById('hero-vfx-canvas');
    const hero = document.getElementById('hero');
    if (!canvas || !hero) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let presetKey = 'ember';
    let paused = prefersReduced;
    let inView = true;
    let rafId = null;

    let width = 1280;
    let height = 720;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    const pointer = { x: 0.68, y: 0.45, active: false, vx: 0, vy: 0 };
    const shockwaves = [];
    const motes = [];
    const sparks = [];
    const MAX_MOTES = 70;
    const MAX_SPARKS = 110;

    const fpsEl = document.getElementById('vfx-fps');
    const countEl = document.getElementById('vfx-particles');
    const clockEl = document.getElementById('vfx-clock');
    const pauseBtn = document.getElementById('vfx-pause-btn');
    const presetBtns = Array.from(document.querySelectorAll('[data-vfx-preset]'));

    function seedParticles() {
      motes.length = 0;
      sparks.length = 0;
      for (let i = 0; i < MAX_MOTES; i++) {
        motes.push({
          x: Math.random() * width,
          y: Math.random() * height,
          z: 0.3 + Math.random() * 0.9,
          r: 0.7 + Math.random() * 1.9,
          drift: (Math.random() - 0.5) * 0.25,
          phase: Math.random() * Math.PI * 2,
        });
      }
      for (let i = 0; i < MAX_SPARKS; i++) {
        sparks.push(createSpark(Math.random() * width, Math.random() * height, false));
      }
    }

    function createSpark(x, y, burst) {
      const p = PRESETS[presetKey];
      const angle = burst ? Math.random() * Math.PI * 2 : -Math.PI * 0.5 + (Math.random() - 0.5) * 0.9;
      const speed = burst ? 1.2 + Math.random() * 3.8 : 0.25 + Math.random() * 0.7;
      return {
        x,
        y,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed - (burst ? 0.4 : 0.55),
        life: burst ? 1 : Math.random(),
        decay: burst ? 0.014 + Math.random() * 0.018 : 0.0028 + Math.random() * 0.004,
        size: burst ? 1.4 + Math.random() * 2.2 : 0.9 + Math.random() * 1.8,
        color: p.sparkColors[Math.floor(Math.random() * p.sparkColors.length)],
        seed: Math.random() * 100,
      };
    }

    function resize() {
      const rect = hero.getBoundingClientRect();
      width = Math.max(320, Math.round(rect.width));
      height = Math.max(420, Math.round(rect.height));
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (motes.length === 0) seedParticles();
    }

    function drawRunicRing(cx, cy, radius, tiltX, tiltY, rot, segments, color, alpha, dashed) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(1, Math.max(0.32, Math.cos(tiltX)));
      ctx.rotate(tiltY);
      ctx.beginPath();
      if (dashed) ctx.setLineDash([4, 9]);
      ctx.strokeStyle = color;
      ctx.globalAlpha = alpha;
      ctx.lineWidth = dashed ? 1.1 : 1.4;
      ctx.arc(0, 0, radius, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);

      for (let i = 0; i < segments; i++) {
        const a = rot + (i / segments) * Math.PI * 2;
        const inner = i % 3 === 0 ? radius - 10 : radius - 5;
        const outer = i % 6 === 0 ? radius + 8 : radius + 2;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * inner, Math.sin(a) * inner);
        ctx.lineTo(Math.cos(a) * outer, Math.sin(a) * outer);
        ctx.globalAlpha = i % 6 === 0 ? Math.min(1, alpha * 1.45) : alpha * 0.72;
        ctx.lineWidth = i % 6 === 0 ? 1.6 : 0.9;
        ctx.stroke();

        if (i % 6 === 0) {
          const rx = Math.cos(a) * (radius + 14);
          const ry = Math.sin(a) * (radius + 14);
          ctx.beginPath();
          ctx.arc(rx, ry, 2.2, 0, Math.PI * 2);
          ctx.fillStyle = PRESETS[presetKey].secondary;
          ctx.globalAlpha = Math.min(0.9, alpha * 1.3);
          ctx.fill();
        }
      }
      ctx.restore();
    }

    let time = 0;
    let lastTs = performance.now();
    let fpsAccum = 0;
    let fpsFrames = 0;

    function renderFrame(ts) {
      const dt = Math.min(0.05, Math.max(0.001, (ts - lastTs) / 1000));
      lastTs = ts;
      if (!paused) time += dt;

      const p = PRESETS[presetKey];
      ctx.clearRect(0, 0, width, height);

      const isNarrow = width < 860;
      const astX = isNarrow ? width * 0.5 : width * 0.72 + (pointer.x - 0.5) * 28;
      const astY = isNarrow ? height * 0.3 : height * 0.48 + (pointer.y - 0.5) * 20;
      const baseR = Math.min(width, height) * (isNarrow ? 0.3 : 0.31);

      // Subtle volumetric core glow
      const glow = ctx.createRadialGradient(astX, astY, 6, astX, astY, baseR * 1.75);
      glow.addColorStop(0, p.coreGlow);
      glow.addColorStop(0.45, p.ringGlow);
      glow.addColorStop(1, 'rgba(6, 9, 14, 0)');
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, width, height);

      // 3D-projected concentric runic astrolabe
      drawRunicRing(astX, astY, baseR * 1.24, 0.25 + Math.sin(time * 0.16) * 0.14, time * 0.04, -time * 0.07, 72, p.brass, 0.22, true);
      drawRunicRing(astX, astY, baseR * 1.02, 0.85 + Math.sin(time * 0.22) * 0.18, -0.38, time * 0.13, 36, p.brassBright, 0.44, false);
      drawRunicRing(astX, astY, baseR * 0.82, 0.55 + Math.cos(time * 0.19) * 0.24, 0.62, -time * 0.2, 24, p.secondary, 0.38, false);
      drawRunicRing(astX, astY, baseR * 0.56, 1.08 + Math.sin(time * 0.29) * 0.22, 0.15 + time * 0.05, time * 0.3, 18, p.primary, 0.48, false);

      // Center sigil core
      ctx.save();
      ctx.translate(astX, astY);
      ctx.rotate(time * 0.18);
      ctx.strokeStyle = p.brassBright;
      ctx.globalAlpha = 0.65;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2;
        const r = i % 2 === 0 ? baseR * 0.18 : baseR * 0.09;
        if (i === 0) ctx.moveTo(Math.cos(a) * r, Math.sin(a) * r);
        else ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      }
      ctx.closePath();
      ctx.stroke();
      ctx.restore();

      // Parallax depth dust motes
      for (const m of motes) {
        if (!paused) {
          m.y -= 0.14 * m.z;
          m.x += m.drift + Math.sin(time * 0.6 + m.phase) * 0.15;
          if (m.y < -10) {
            m.y = height + 10;
            m.x = Math.random() * width;
          }
          if (m.x < -10) m.x = width + 10;
          if (m.x > width + 10) m.x = -10;
        }
        const ox = (pointer.x - 0.5) * -22 * m.z;
        const oy = (pointer.y - 0.5) * -14 * m.z;
        ctx.beginPath();
        ctx.arc(m.x + ox, m.y + oy, m.r, 0, Math.PI * 2);
        ctx.fillStyle = p.moteColor;
        ctx.globalAlpha = 0.25 + 0.45 * m.z;
        ctx.fill();
      }

      // Curl-turbulence ember sparks with pointer deflection
      const px = pointer.x * width;
      const py = pointer.y * height;
      for (let i = sparks.length - 1; i >= 0; i--) {
        const s = sparks[i];
        if (!paused) {
          const curl = Math.sin(s.y * 0.011 + time * 1.1 + s.seed) * 0.045;
          const swirl = Math.cos(s.x * 0.009 - time * 0.8 + s.seed) * 0.03;
          s.vx += curl;
          s.vy += swirl - 0.008;

          if (pointer.active) {
            const dx = s.x - px;
            const dy = s.y - py;
            const distSq = dx * dx + dy * dy;
            if (distSq > 1 && distSq < 19000) {
              const force = (1 - distSq / 19000) * 0.22;
              const inv = 1 / Math.sqrt(distSq);
              s.vx += dx * inv * force;
              s.vy += dy * inv * force;
            }
          }

          s.vx *= 0.985;
          s.vy *= 0.985;
          s.x += s.vx;
          s.y += s.vy;
          s.life -= s.decay;

          if (s.life <= 0 || s.y < -20 || s.x < -20 || s.x > width + 20) {
            if (sparks.length > MAX_SPARKS) {
              sparks.splice(i, 1);
              continue;
            }
            const angle = Math.random() * Math.PI * 2;
            const spawnR = baseR * (0.45 + Math.random() * 0.65);
            sparks[i] = createSpark(astX + Math.cos(angle) * spawnR, astY + Math.sin(angle) * spawnR, false);
          }
        }
        ctx.globalAlpha = Math.max(0, Math.min(1, s.life * 0.92));
        ctx.fillStyle = s.color;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.size, 0, Math.PI * 2);
        ctx.fill();
      }

      // Shockwave rings (click-to-emit)
      for (let i = shockwaves.length - 1; i >= 0; i--) {
        const w = shockwaves[i];
        if (!paused) {
          w.r += 260 * dt;
          w.alpha -= 1.05 * dt;
          if (w.alpha <= 0) {
            shockwaves.splice(i, 1);
            continue;
          }
        }
        ctx.beginPath();
        ctx.arc(w.x, w.y, w.r, 0, Math.PI * 2);
        ctx.strokeStyle = p.brassBright;
        ctx.globalAlpha = Math.max(0, w.alpha * 0.85);
        ctx.lineWidth = 1.6;
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(w.x, w.y, Math.max(0, w.r - 12), 0, Math.PI * 2);
        ctx.strokeStyle = p.secondary;
        ctx.globalAlpha = Math.max(0, w.alpha * 0.45);
        ctx.lineWidth = 1;
        ctx.stroke();
      }

      ctx.globalAlpha = 1;

      // Telemetry update (~2x/sec)
      fpsAccum += dt;
      fpsFrames += 1;
      if (fpsAccum >= 0.5) {
        const fps = paused ? 0 : Math.min(120, Math.round(fpsFrames / fpsAccum));
        if (fpsEl) fpsEl.textContent = paused ? 'PAUSED' : `${fps} FPS`;
        if (countEl) countEl.textContent = String(motes.length + sparks.length);
        fpsAccum = 0;
        fpsFrames = 0;
      }

      if (!paused && inView) {
        rafId = requestAnimationFrame(renderFrame);
      } else {
        rafId = null;
      }
    }

    function ensureLoop() {
      if (!rafId && !paused && inView) {
        lastTs = performance.now();
        rafId = requestAnimationFrame(renderFrame);
      }
    }

    function drawStaticOnce() {
      lastTs = performance.now();
      renderFrame(lastTs);
    }

    function updatePauseButton() {
      if (!pauseBtn) return;
      // Label switches between Pause/Resume Motion; omit aria-pressed per accessibility guidance
      pauseBtn.textContent = paused ? 'Resume Motion' : 'Pause Motion';
    }

    function emitPulse(clientX, clientY) {
      const rect = canvas.getBoundingClientRect();
      const x = clientX - rect.left;
      const y = clientY - rect.top;
      shockwaves.push({ x, y, r: 10, alpha: 0.95 });
      for (let i = 0; i < 18 && sparks.length < MAX_SPARKS + 45; i++) {
        sparks.push(createSpark(x, y, true));
      }
      if (paused) drawStaticOnce();
      else ensureLoop();
    }

    canvas.addEventListener('pointermove', (e) => {
      const rect = canvas.getBoundingClientRect();
      pointer.x = (e.clientX - rect.left) / Math.max(1, rect.width);
      pointer.y = (e.clientY - rect.top) / Math.max(1, rect.height);
      pointer.active = true;
    });

    canvas.addEventListener('pointerleave', () => {
      pointer.active = false;
    });

    canvas.addEventListener('click', (e) => {
      emitPulse(e.clientX, e.clientY);
    });

    presetBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const key = btn.dataset.vfxPreset;
        if (!PRESETS[key]) return;
        presetKey = key;
        presetBtns.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
        sparks.forEach((s) => {
          const palette = PRESETS[presetKey].sparkColors;
          s.color = palette[Math.floor(Math.random() * palette.length)];
        });
        const rect = canvas.getBoundingClientRect();
        emitPulse(rect.left + rect.width * 0.72, rect.top + rect.height * 0.48);
      });
    });

    if (pauseBtn) {
      updatePauseButton();
      pauseBtn.addEventListener('click', () => {
        paused = !paused;
        updatePauseButton();
        if (paused) {
          if (rafId) cancelAnimationFrame(rafId);
          rafId = null;
          if (fpsEl) fpsEl.textContent = 'PAUSED';
        } else {
          ensureLoop();
        }
      });
    }

    // Pause animation when hero scrolls offscreen
    const visObserver = new IntersectionObserver(
      (entries) => {
        inView = entries.some((entry) => entry.isIntersecting);
        if (!inView && rafId) {
          cancelAnimationFrame(rafId);
          rafId = null;
        } else {
          ensureLoop();
        }
      },
      { threshold: 0.05 }
    );
    visObserver.observe(hero);

    // Live IST Clock
    function updateClock() {
      if (!clockEl) return;
      try {
        const fmt = new Intl.DateTimeFormat('en-IN', {
          timeZone: 'Asia/Kolkata',
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
          hour12: false,
        });
        clockEl.textContent = `${fmt.format(new Date())} IST`;
      } catch {
        clockEl.textContent = new Date().toTimeString().slice(0, 8) + ' UTC';
      }
    }
    updateClock();
    setInterval(updateClock, 1000);

    window.addEventListener('resize', () => {
      resize();
      if (paused) drawStaticOnce();
    });

    resize();
    drawStaticOnce();
    if (!paused) ensureLoop();
  }

  document.addEventListener('DOMContentLoaded', initHeroVfx);
})();
