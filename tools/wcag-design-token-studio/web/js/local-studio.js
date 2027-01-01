/* Client-side color-science engine mirroring src/token_studio/ for offline browser mode. */
(function (root) {
  "use strict";

  const CVD_MATRICES = {
    protanopia: [0.152286, 1.052583, -0.204868, 0.114503, 0.786281, 0.099216, -0.003882, -0.048116, 1.051998],
    deuteranopia: [0.367322, 0.860646, -0.227968, 0.280085, 0.672501, 0.047413, -0.011820, 0.042940, 0.968881],
    tritanopia: [1.255528, -0.076749, -0.178779, -0.078411, 0.930809, 0.147602, 0.004733, 0.691367, 0.303900],
    achromatopsia: [0.2126, 0.7152, 0.0722, 0.2126, 0.7152, 0.0722, 0.2126, 0.7152, 0.0722],
  };

  function clamp01(v) {
    return Math.max(0, Math.min(1, v));
  }

  function normalizeHex(hex) {
    const raw = String(hex || "").trim();
    const m6 = /^#?([0-9a-fA-F]{6})$/.exec(raw);
    if (m6) return "#" + m6[1].toLowerCase();
    const m3 = /^#?([0-9a-fA-F]{3})$/.exec(raw);
    if (m3) {
      const h = m3[1].toLowerCase();
      return "#" + h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    }
    throw new Error("Invalid hex color: " + raw);
  }

  function hexToRgb(hex) {
    const h = normalizeHex(hex).slice(1);
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }

  function rgbToHex(r, g, b) {
    const to2 = (n) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, "0");
    return "#" + to2(r) + to2(g) + to2(b);
  }

  function srgbToLinear(c) {
    const v = clamp01(c);
    return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  }

  function linearToSrgb(c) {
    const v = clamp01(c);
    return v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055;
  }

  function relLuminance(hex) {
    const [r, g, b] = hexToRgb(hex);
    return 0.2126 * srgbToLinear(r / 255) + 0.7152 * srgbToLinear(g / 255) + 0.0722 * srgbToLinear(b / 255);
  }

  function contrastRatio(fg, bg) {
    const l1 = relLuminance(fg);
    const l2 = relLuminance(bg);
    const hi = Math.max(l1, l2);
    const lo = Math.min(l1, l2);
    return Math.round(((hi + 0.05) / (lo + 0.05)) * 100) / 100;
  }

  function gradeWcag(ratio) {
    if (ratio >= 7.0) return "AAA";
    if (ratio >= 4.5) return "AA";
    if (ratio >= 3.0) return "AA_LARGE";
    return "FAIL";
  }

  function apcaLuminance(hex) {
    const [r, g, b] = hexToRgb(hex);
    let y = 0.2126729 * Math.pow(r / 255, 2.4) + 0.7151522 * Math.pow(g / 255, 2.4) + 0.0721750 * Math.pow(b / 255, 2.4);
    if (y < 0.022) y += Math.pow(0.022 - y, 1.414);
    return y;
  }

  function apcaContrast(fg, bg) {
    const txtY = apcaLuminance(fg);
    const bgY = apcaLuminance(bg);
    if (Math.abs(bgY - txtY) < 0.0005) return 0;
    if (bgY > txtY) {
      const sapc = (Math.pow(bgY, 0.56) - Math.pow(txtY, 0.57)) * 1.14;
      if (sapc < 0.1) return 0;
      return Math.round((sapc - 0.027) * 1000) / 10;
    }
    const sapc = (Math.pow(bgY, 0.65) - Math.pow(txtY, 0.62)) * 1.14;
    if (sapc > -0.1) return 0;
    return Math.round((sapc + 0.027) * 1000) / 10;
  }

  function gradeApca(lc) {
    const mag = Math.abs(lc);
    if (mag >= 90) return "Lc90_BODY_PREF";
    if (mag >= 75) return "Lc75_BODY";
    if (mag >= 60) return "Lc60_CONTENT";
    if (mag >= 45) return "Lc45_LARGE";
    if (mag >= 30) return "Lc30_SPOT";
    return "FAIL";
  }

  function linearToOklab(r, g, b) {
    const l_ = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b;
    const m_ = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b;
    const s_ = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b;
    const lc = Math.cbrt(l_);
    const mc = Math.cbrt(m_);
    const sc = Math.cbrt(s_);
    return [
      0.2104542553 * lc + 0.7936177850 * mc - 0.0040720468 * sc,
      1.9779984951 * lc - 2.4285922050 * mc + 0.4505937099 * sc,
      0.0259040371 * lc + 0.7827717662 * mc - 0.8086757660 * sc,
    ];
  }

  function oklabToLinear(L, a, b) {
    const lc = L + 0.3963377774 * a + 0.2158037573 * b;
    const mc = L - 0.1055613458 * a - 0.0638541728 * b;
    const sc = L - 0.0894841775 * a - 1.2914855480 * b;
    const l = lc * lc * lc;
    const m = mc * mc * mc;
    const s = sc * sc * sc;
    return [
      4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
      -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
      -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    ];
  }

  function hexToOklch(hex) {
    const [r, g, b] = hexToRgb(hex);
    const [L, a, bl] = linearToOklab(srgbToLinear(r / 255), srgbToLinear(g / 255), srgbToLinear(b / 255));
    const C = Math.hypot(a, bl);
    const H = C < 1e-6 ? 0 : ((Math.atan2(bl, a) * 180) / Math.PI + 360) % 360;
    return [L, C, H];
  }

  function inGamut(r, g, b) {
    const eps = 1e-4;
    return r >= -eps && r <= 1 + eps && g >= -eps && g <= 1 + eps && b >= -eps && b <= 1 + eps;
  }

  function oklchToHex(L, C, H) {
    const cL = clamp01(L);
    const cC = Math.max(0, C);
    const rad = (H * Math.PI) / 180;
    let [lr, lg, lb] = oklabToLinear(cL, cC * Math.cos(rad), cC * Math.sin(rad));
    if (!inGamut(lr, lg, lb)) {
      let lo = 0;
      let hi = cC;
      for (let i = 0; i < 16; i += 1) {
        const mid = (lo + hi) * 0.5;
        const [mr, mg, mb] = oklabToLinear(cL, mid * Math.cos(rad), mid * Math.sin(rad));
        if (inGamut(mr, mg, mb)) lo = mid;
        else hi = mid;
      }
      [lr, lg, lb] = oklabToLinear(cL, lo * Math.cos(rad), lo * Math.sin(rad));
    }
    return rgbToHex(linearToSrgb(lr) * 255, linearToSrgb(lg) * 255, linearToSrgb(lb) * 255);
  }

  function deltaEOklab(hexA, hexB) {
    const [r1, g1, b1] = hexToRgb(hexA);
    const [r2, g2, b2] = hexToRgb(hexB);
    const [l1, a1, bl1] = linearToOklab(srgbToLinear(r1 / 255), srgbToLinear(g1 / 255), srgbToLinear(b1 / 255));
    const [l2, a2, bl2] = linearToOklab(srgbToLinear(r2 / 255), srgbToLinear(g2 / 255), srgbToLinear(b2 / 255));
    return Math.round(Math.sqrt((l1 - l2) ** 2 + (a1 - a2) ** 2 + (bl1 - bl2) ** 2) * 10000) / 10000;
  }

  function meetsTargets(fg, bg, targetWcag, targetApca) {
    if (contrastRatio(fg, bg) < targetWcag) return false;
    if (targetApca > 0 && Math.abs(apcaContrast(fg, bg)) < targetApca) return false;
    return true;
  }

  function searchDirection(startL, endL, c, h, bg, targetWcag, targetApca) {
    const edge = oklchToHex(endL, c, h);
    if (!meetsTargets(edge, bg, targetWcag, targetApca)) return null;
    let lo = 0;
    let hi = 1;
    let best = edge;
    for (let i = 0; i < 18; i += 1) {
      const mid = (lo + hi) * 0.5;
      const cand = oklchToHex(startL + (endL - startL) * mid, c, h);
      if (meetsTargets(cand, bg, targetWcag, targetApca)) {
        best = cand;
        hi = mid;
      } else {
        lo = mid;
      }
    }
    return best;
  }

  function remediateOklch(fgHex, bgHex, targetWcag, targetApca, lockChroma) {
    const fg = normalizeHex(fgHex);
    const bg = normalizeHex(bgHex);
    const wcagBefore = contrastRatio(fg, bg);
    const apcaBefore = apcaContrast(fg, bg);
    const [l0, c0, h0] = hexToOklch(fg);

    if (meetsTargets(fg, bg, targetWcag, targetApca)) {
      return {
        fg_before: fg, fg_after: fg, bg_hex: bg,
        target_wcag: targetWcag, target_apca: targetApca,
        wcag_before: wcagBefore, wcag_after: wcagBefore,
        apca_before: apcaBefore, apca_after: apcaBefore,
        delta_l: 0, delta_c: 0, delta_h: 0,
        achieved: true, strategy: "already_compliant",
      };
    }

    const dirs = relLuminance(bg) < 0.35
      ? [[1.0, "oklch_lighten"], [0.0, "oklch_darken"]]
      : [[0.0, "oklch_darken"], [1.0, "oklch_lighten"]];

    let chosen = null;
    let strategy = "constrained_unachieved";
    for (const [endL, label] of dirs) {
      const cand = searchDirection(l0, endL, c0, h0, bg, targetWcag, targetApca);
      if (cand) { chosen = cand; strategy = label; break; }
    }
    if (!chosen && !lockChroma) {
      for (const scale of [0.7, 0.4, 0.15, 0.0]) {
        for (const [endL, label] of dirs) {
          const cand = searchDirection(l0, endL, c0 * scale, h0, bg, targetWcag, targetApca);
          if (cand) { chosen = cand; strategy = label + "_chroma_relaxed"; break; }
        }
        if (chosen) break;
      }
    }
    const achieved = chosen !== null;
    if (!chosen) chosen = oklchToHex(dirs[0][0], c0, h0);
    const [l1, c1, h1] = hexToOklch(chosen);
    let dh = Math.abs(h1 - h0);
    if (dh > 180) dh = 360 - dh;
    return {
      fg_before: fg, fg_after: chosen, bg_hex: bg,
      target_wcag: targetWcag, target_apca: targetApca,
      wcag_before: wcagBefore, wcag_after: contrastRatio(chosen, bg),
      apca_before: apcaBefore, apca_after: apcaContrast(chosen, bg),
      delta_l: Math.round((l1 - l0) * 10000) / 10000,
      delta_c: Math.round((c1 - c0) * 10000) / 10000,
      delta_h: Math.round(dh * 100) / 100,
      achieved, strategy,
    };
  }

  function simulateCvd(hex, mode) {
    const key = String(mode || "normal").toLowerCase();
    if (key === "normal" || !CVD_MATRICES[key]) return normalizeHex(hex);
    const m = CVD_MATRICES[key];
    const [r, g, b] = hexToRgb(hex);
    const lr = srgbToLinear(r / 255);
    const lg = srgbToLinear(g / 255);
    const lb = srgbToLinear(b / 255);
    return rgbToHex(
      linearToSrgb(lr * m[0] + lg * m[1] + lb * m[2]) * 255,
      linearToSrgb(lr * m[3] + lg * m[4] + lb * m[5]) * 255,
      linearToSrgb(lr * m[6] + lg * m[7] + lb * m[8]) * 255
    );
  }

  function auditPalette(tokens, minRatio) {
    const pairs = [];
    let passing = 0;
    let aaa = 0;
    let apcaOk = 0;
    const entries = Object.entries(tokens);
    for (const [fgName, fgHex] of entries) {
      for (const [bgName, bgHex] of entries) {
        if (fgName === bgName) continue;
        const r = contrastRatio(fgHex, bgHex);
        const lc = apcaContrast(fgHex, bgHex);
        if (r >= minRatio) passing += 1;
        if (r >= 7.0) aaa += 1;
        if (Math.abs(lc) >= 60.0) apcaOk += 1;
        pairs.push({
          fg: fgName, fg_hex: fgHex, bg: bgName, bg_hex: bgHex,
          wcag_ratio: r, wcag_grade: gradeWcag(r),
          passes_aa: r >= 4.5, passes_aaa: r >= 7.0,
          apca_lc: lc, apca_grade: gradeApca(lc),
        });
      }
    }
    return { total_pairs: pairs.length, passing_pairs: passing, aaa_pairs: aaa, apca_readable_pairs: apcaOk, min_ratio: minRatio, pairs };
  }

  function auditCvdPalette(tokens, minDeltaE) {
    const modes = ["protanopia", "deuteranopia", "tritanopia", "achromatopsia"];
    const keys = Object.keys(tokens);
    const simulated = {};
    const collisions = [];
    let total = 0;
    let dist = 0;
    for (const mode of modes) {
      const simMap = {};
      for (const k of keys) simMap[k] = simulateCvd(tokens[k], mode);
      simulated[mode] = simMap;
      for (let i = 0; i < keys.length; i += 1) {
        for (let j = i + 1; j < keys.length; j += 1) {
          const ka = keys[i];
          const kb = keys[j];
          const de = deltaEOklab(simMap[ka], simMap[kb]);
          total += 1;
          if (de >= minDeltaE) dist += 1;
          else collisions.push({ mode, token_a: ka, token_b: kb, sim_a: simMap[ka], sim_b: simMap[kb], delta_e: de });
        }
      }
    }
    return {
      simulated,
      total_mode_pairs: total,
      distinguishable_pairs: dist,
      separation_rate: Math.round((dist / Math.max(1, total)) * 10000) / 10000,
      collisions,
    };
  }

  function parseDtcg(doc) {
    if (!doc || typeof doc !== "object" || Array.isArray(doc)) throw new Error("DTCG document must be a JSON object.");
    const raw = {};
    function walk(node, prefix) {
      if (Object.prototype.hasOwnProperty.call(node, "$value")) {
        if (typeof node.$value !== "string") throw new Error("Token '" + prefix + "' requires string $value.");
        raw[prefix] = node.$value;
        return;
      }
      for (const [k, v] of Object.entries(node)) {
        if (k.startsWith("$")) continue;
        const path = prefix ? prefix + "." + k : k;
        if (v && typeof v === "object" && !Array.isArray(v)) walk(v, path);
        else if (typeof v === "string") raw[path] = v;
        else throw new Error("Invalid node type at '" + path + "'.");
      }
    }
    walk(doc, "");
    const resolved = {};
    const aliasRe = /^\{([A-Za-z0-9_.\-]+)\}$/;
    function resolve(name, seen) {
      if (Object.prototype.hasOwnProperty.call(resolved, name)) return resolved[name];
      if (!Object.prototype.hasOwnProperty.call(raw, name)) throw new Error("Unresolved DTCG alias: {" + name + "}");
      const m = aliasRe.exec(raw[name].trim());
      if (m) {
        const target = m[1];
        if (seen.has(target)) throw new Error("Circular DTCG alias: " + name + " -> " + target);
        const nextSeen = new Set(seen);
        nextSeen.add(name);
        resolved[name] = resolve(target, nextSeen);
      } else {
        resolved[name] = normalizeHex(raw[name]);
      }
      return resolved[name];
    }
    for (const k of Object.keys(raw)) resolve(k, new Set());
    const flat = {};
    for (const [k, v] of Object.entries(resolved)) flat[k.replace(/\./g, "-")] = v;
    return flat;
  }

  function exportTokens(flat, fmt) {
    const entries = Object.entries(flat);
    if (fmt === "css") {
      return ":root {\n  color-scheme: light dark;\n" + entries.map(([k, v]) => `  --color-${k}: ${v};`).join("\n") + "\n}\n";
    }
    if (fmt === "scss") {
      return entries.map(([k, v]) => `$color-${k}: ${v};`).join("\n") + "\n";
    }
    if (fmt === "tailwind") {
      return "@theme {\n" + entries.map(([k, v]) => `  --color-${k}: ${v};`).join("\n") + "\n}\n";
    }
    if (fmt === "tailwind_json") {
      return JSON.stringify({ theme: { extend: { colors: flat } } }, null, 2) + "\n";
    }
    if (fmt === "android_xml") {
      return "<resources>\n" + entries.map(([k, v]) => `  <color name="${k.replace(/-/g, "_")}">${v}</color>`).join("\n") + "\n</resources>\n";
    }
    if (fmt === "w3c") {
      const obj = {};
      for (const [k, v] of entries) obj[k] = { $value: v, $type: "color" };
      return JSON.stringify(obj, null, 2) + "\n";
    }
    if (fmt === "figma") {
      return JSON.stringify({
        collection: "DesignTokens",
        modes: ["default"],
        variables: entries.map(([k, v]) => ({ name: k.replace(/-/g, "/"), type: "COLOR", valuesByMode: { default: v } })),
      }, null, 2) + "\n";
    }
    if (fmt === "unreal_json") {
      const palette = {};
      for (const [k, v] of entries) {
        const [r, g, b] = hexToRgb(v);
        palette[k.replace(/-/g, "_")] = {
          Hex: v.toUpperCase(),
          LinearColor: {
            R: Math.round(srgbToLinear(r / 255) * 1e6) / 1e6,
            G: Math.round(srgbToLinear(g / 255) * 1e6) / 1e6,
            B: Math.round(srgbToLinear(b / 255) * 1e6) / 1e6,
            A: 1.0,
          },
        };
      }
      return JSON.stringify({ SlateColorPalette: palette }, null, 2) + "\n";
    }
    if (fmt === "unreal_ini") {
      const lines = ["[/Script/SlateCore.DesignTokenTheme]"];
      for (const [k, v] of entries) {
        const [r, g, b] = hexToRgb(v);
        lines.push(`+Palette=(Name="${k.replace(/-/g, "_")}",Color=(R=${srgbToLinear(r / 255).toFixed(6)},G=${srgbToLinear(g / 255).toFixed(6)},B=${srgbToLinear(b / 255).toFixed(6)},A=1.000000))`);
      }
      return lines.join("\n") + "\n";
    }
    throw new Error("Unsupported export format: " + fmt);
  }

  root.LOCAL_TOKEN_STUDIO = {
    normalizeHex, contrastRatio, gradeWcag, apcaContrast, gradeApca,
    remediateOklch, simulateCvd, auditPalette, auditCvdPalette, parseDtcg, exportTokens,
  };
})(window);
