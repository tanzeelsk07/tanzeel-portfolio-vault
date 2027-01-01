/* Offline client-side engine mirroring src/ai_eval_suite/ core algorithms. */
(function (root) {
  "use strict";

  function updateElo(ra, rb, outcome, k = 24) {
    const ea = 1 / (1 + Math.pow(10, (rb - ra) / 400));
    const sa = outcome === "a" ? 1 : outcome === "b" ? 0 : 0.5;
    const d = k * (sa - ea);
    return [ra + d, rb - d];
  }

  function rankVotes(votes) {
    const models = Array.from(new Set(votes.flatMap((v) => [v.model_a, v.model_b]))).sort();
    const n = models.length;
    if (n === 0) return [];
    const idx = Object.fromEntries(models.map((m, i) => [m, i]));
    const elo = Object.fromEntries(models.map((m) => [m, 1000]));
    const matches = Object.fromEntries(models.map((m) => [m, 0]));
    const wins = Array(n).fill(0);
    const pairN = Array.from({ length: n }, () => Array(n).fill(0));
    const rawWins = Object.fromEntries(models.map((m) => [m, 0]));

    for (const v of votes) {
      if (v.model_a === v.model_b) continue;
      const [na, nb] = updateElo(elo[v.model_a], elo[v.model_b], v.outcome);
      elo[v.model_a] = na;
      elo[v.model_b] = nb;
      matches[v.model_a] += 1;
      matches[v.model_b] += 1;
      const ia = idx[v.model_a];
      const ib = idx[v.model_b];
      pairN[ia][ib] += 1;
      pairN[ib][ia] += 1;
      if (v.outcome === "a") { wins[ia] += 1; rawWins[v.model_a] += 1; }
      else if (v.outcome === "b") { wins[ib] += 1; rawWins[v.model_b] += 1; }
      else { wins[ia] += 0.5; wins[ib] += 0.5; rawWins[v.model_a] += 0.5; rawWins[v.model_b] += 0.5; }
    }

    const prior = 0.05;
    let s = Array(n).fill(1);
    for (let iter = 0; iter < 150; iter += 1) {
      const next = Array(n).fill(1);
      for (let i = 0; i < n; i += 1) {
        let denom = 0;
        for (let j = 0; j < n; j += 1) {
          if (i !== j) denom += (pairN[i][j] + prior) / Math.max(1e-9, s[i] + s[j]);
        }
        next[i] = (wins[i] + 0.5 * prior * (n - 1)) / Math.max(1e-9, denom);
      }
      const geo = Math.exp(next.reduce((acc, x) => acc + Math.log(Math.max(1e-9, x)), 0) / n);
      for (let i = 0; i < n; i += 1) next[i] /= geo;
      if (Math.max(...next.map((x, i) => Math.abs(x - s[i]))) < 1e-6) { s = next; break; }
      s = next;
    }

    const scale = 400 / Math.log(10);
    return models.map((m, i) => {
      let fisher = 0;
      for (let j = 0; j < n; j += 1) {
        if (i === j) continue;
        const p = s[i] / (s[i] + s[j]);
        fisher += (pairN[i][j] + prior) * p * (1 - p);
      }
      const bt = 1000 + scale * Math.log(Math.max(1e-9, s[i]));
      const hw = 1.96 * scale / Math.sqrt(Math.max(1e-9, fisher));
      return {
        model: m,
        elo: Math.round(elo[m] * 100) / 100,
        bt_score: Math.round(bt * 100) / 100,
        bt_ci_low: Math.round((bt - hw) * 100) / 100,
        bt_ci_high: Math.round((bt + hw) * 100) / 100,
        matches: matches[m],
        win_rate: Math.round((rawWins[m] / Math.max(1, matches[m])) * 1000) / 10,
      };
    }).sort((a, b) => b.bt_score - a.bt_score);
  }

  function cohensKappa(a, b) {
    const pairs = [];
    for (let i = 0; i < Math.min(a.length, b.length); i += 1) {
      if (a[i] !== null && b[i] !== null) pairs.push([a[i], b[i]]);
    }
    const n = pairs.length;
    if (!n) return null;
    const obs = pairs.filter(([x, y]) => x === y).length / n;
    const ca = {};
    const cb = {};
    for (const [x, y] of pairs) { ca[x] = (ca[x] || 0) + 1; cb[y] = (cb[y] || 0) + 1; }
    const cats = new Set([...Object.keys(ca), ...Object.keys(cb)]);
    let exp = 0;
    for (const c of cats) exp += ((ca[c] || 0) / n) * ((cb[c] || 0) / n);
    if (Math.abs(1 - exp) < 1e-12) return obs === 1 ? 1 : 0;
    return Math.round(((obs - exp) / (1 - exp)) * 10000) / 10000;
  }

  function fleissKappa(matrix) {
    const rows = matrix.map((r) => r.filter((v) => v !== null));
    if (!rows.length) return null;
    const k = rows[0].length;
    if (k < 2 || rows.some((r) => r.length !== k)) return null;
    const catTotals = {};
    let piSum = 0;
    for (const row of rows) {
      const cnt = {};
      for (const v of row) { cnt[v] = (cnt[v] || 0) + 1; catTotals[v] = (catTotals[v] || 0) + 1; }
      piSum += Object.values(cnt).reduce((acc, c) => acc + c * (c - 1), 0) / (k * (k - 1));
    }
    const pBar = piSum / rows.length;
    const tot = rows.length * k;
    const pE = Object.values(catTotals).reduce((acc, c) => acc + Math.pow(c / tot, 2), 0);
    if (Math.abs(1 - pE) < 1e-12) return pBar === 1 ? 1 : 0;
    return Math.round(((pBar - pE) / (1 - pE)) * 10000) / 10000;
  }

  function krippendorffAlpha(matrix, mode) {
    const usable = matrix.map((r) => r.filter((v) => v !== null)).filter((r) => r.length >= 2);
    if (!usable.length) return null;
    const cats = Array.from(new Set(usable.flat())).sort((a, b) => Number(a) - Number(b));
    if (cats.length <= 1) return 1;
    const idx = Object.fromEntries(cats.map((c, i) => [String(c), i]));
    const k = cats.length;
    const coinc = Array.from({ length: k }, () => Array(k).fill(0));
    for (const row of usable) {
      const d = row.length - 1;
      for (let i = 0; i < row.length; i += 1) {
        for (let j = 0; j < row.length; j += 1) {
          if (i !== j) coinc[idx[String(row[i])]][idx[String(row[j])]] += 1 / d;
        }
      }
    }
    const marg = coinc.map((r) => r.reduce((a, b) => a + b, 0));
    const nTot = marg.reduce((a, b) => a + b, 0);
    const distSq = (i, j) => {
      if (i === j) return 0;
      if (mode !== "ordinal") return 1;
      const lo = Math.min(i, j);
      const hi = Math.max(i, j);
      let s = 0;
      for (let g = lo; g <= hi; g += 1) s += marg[g];
      const val = s - 0.5 * (marg[lo] + marg[hi]);
      return val * val;
    };
    let dObs = 0;
    let dExp = 0;
    for (let i = 0; i < k; i += 1) {
      for (let j = i + 1; j < k; j += 1) {
        const w = distSq(i, j);
        dObs += coinc[i][j] * w;
        dExp += marg[i] * marg[j] * w;
      }
    }
    if (dExp <= 1e-12) return dObs <= 1e-12 ? 1 : 0;
    return Math.round((1 - ((nTot - 1) * dObs) / dExp) * 10000) / 10000;
  }

  function computeIaa(matrix, mode) {
    const r = Math.max(...matrix.map((row) => row.length));
    const cVals = [];
    for (let i = 0; i < r; i += 1) {
      for (let j = i + 1; j < r; j += 1) {
        const kv = cohensKappa(matrix.map((row) => row[i] ?? null), matrix.map((row) => row[j] ?? null));
        if (kv !== null) cVals.push(kv);
      }
    }
    const cohen = cVals.length ? Math.round((cVals.reduce((a, b) => a + b, 0) / cVals.length) * 10000) / 10000 : null;
    const fleiss = fleissKappa(matrix);
    const alpha = krippendorffAlpha(matrix, mode);
    const p = alpha ?? fleiss ?? cohen ?? 0;
    const interp = p >= 0.8 ? "almost_perfect" : p >= 0.67 ? "tentative_reliable" : p >= 0.4 ? "moderate" : p >= 0.2 ? "fair" : "poor_retrain_required";
    return { items: matrix.length, raters: r, cohens_kappa_pairwise_mean: cohen, fleiss_kappa: fleiss, krippendorff_alpha: alpha, interpretation: interp };
  }

  function gradeCodeStatic(code, lang) {
    const findings = [];
    const halluc = [];
    const badApis = [
      ["UActorComponent::SetAutoGCProtected", "Use UPROPERTY() reflection instead."],
      ["UNiagaraComponent::PrewarmGPUNow", "Configure warmup in Niagara System."],
      ["json.safe_loads", "Use json.loads() with try/except."],
      ["list.push", "Use list.append() in Python."],
    ];
    for (const [sym, why] of badApis) {
      if (code.includes(sym)) halluc.push({ api: sym, reason: why });
    }
    if (lang === "python") {
      if (/\beval\s*\(|\bexec\s*\(/.test(code)) findings.push({ rule: "dangerous_call", severity: "CRITICAL", message: "Dynamic eval()/exec() detected.", hint: "Replace with safe parsing." });
      if (/def\s+\w+\([^)]*=\s*\[\s*\]/.test(code)) findings.push({ rule: "mutable_default_arg", severity: "HIGH", message: "Mutable list default argument.", hint: "Default to None." });
      if (/^\s*except\s*:/m.test(code)) findings.push({ rule: "bare_except", severity: "MEDIUM", message: "Bare except catches BaseException.", hint: "Catch specific exception types." });
    } else if (lang === "cpp") {
      if (/\bU[A-Z]\w*\s*\*\s*\w+\s*;/.test(code) && !code.includes("UPROPERTY")) findings.push({ rule: "ue5_raw_uobject_ptr", severity: "HIGH", message: "Raw UObject* without UPROPERTY().", hint: "Use TObjectPtr<T> or TWeakObjectPtr<T>." });
      if (code.includes("LoadSynchronous")) findings.push({ rule: "ue5_sync_load", severity: "MEDIUM", message: "LoadSynchronous() hitches GameThread.", hint: "Use FStreamableManager async load." });
    } else if (lang === "sql") {
      if (/\b(DELETE|UPDATE)\b/i.test(code) && !/\bWHERE\b/i.test(code)) findings.push({ rule: "sql_missing_where", severity: "CRITICAL", message: "DELETE/UPDATE missing WHERE clause.", hint: "Add bounded WHERE predicate." });
      if (/\bSELECT\s+\*/i.test(code)) findings.push({ rule: "sql_select_star", severity: "LOW", message: "Avoid SELECT *.", hint: "Project explicit columns." });
    } else if (lang === "javascript") {
      if (code.includes("innerHTML")) findings.push({ rule: "js_inner_html", severity: "HIGH", message: "Direct innerHTML risks XSS.", hint: "Use textContent." });
    }
    const pen = { CRITICAL: 35, HIGH: 32, MEDIUM: 10, LOW: 4 };
    let score = 100 - findings.reduce((acc, f) => acc + (pen[f.severity] || 5), 0) - halluc.length * 20;
    score = Math.max(0, Math.min(100, score));
    const hasBlock = findings.some((f) => f.severity === "CRITICAL" || f.severity === "HIGH");
    return { passed: !hasBlock && !halluc.length && score >= 70, score, findings, hallucinated_apis: halluc };
  }

  function normalizeDevanagari(text) {
    const digits = { "०": "0", "१": "1", "२": "2", "३": "3", "४": "4", "५": "5", "६": "6", "७": "7", "८": "8", "९": "9" };
    return text.normalize("NFC").replace(/[\u200b-\u200f\ufeff\u2060]/g, "").replace(/[०-९]/g, (d) => digits[d]).replace(/\s+/g, " ").trim();
  }

  function profileText(text) {
    const norm = normalizeDevanagari(text);
    let lat = 0;
    let dev = 0;
    for (const ch of norm) {
      const cp = ch.codePointAt(0);
      if ((cp >= 65 && cp <= 90) || (cp >= 97 && cp <= 122)) lat += 1;
      else if (cp >= 0x0900 && cp <= 0x097f) dev += 1;
    }
    const tot = Math.max(1, lat + dev);
    const latR = lat / tot;
    const devR = dev / tot;
    const words = norm.split(/\s+/).filter(Boolean);
    let lw = 0;
    let dw = 0;
    for (const w of words) {
      if (/[a-zA-Z]/.test(w)) lw += 1;
      if (/[\u0900-\u097f]/.test(w)) dw += 1;
    }
    const wt = lw + dw;
    const cmi = wt > 0 ? Math.round(100 * (1 - Math.max(lw, dw) / wt) * 10) / 10 : 0;
    const isMr = /आहे|परतावा|दिवसांत|माझा|तुमचा|ळ/.test(norm);
    const lang = devR >= 0.85 ? (isMr ? "mr" : "hi") : devR <= 0.15 ? (/\b(mera|nahi|hai|kyun)\b/i.test(norm) ? "hinglish" : "en") : (isMr ? "mr_en" : "hinglish");
    const estTok = Math.round((25 * latR + 45 * devR + 15 * Math.max(0, 1 - latR - devR)) * 10) / 10;
    return { norm, lang, latR: Math.round(latR * 1000) / 10, devR: Math.round(devR * 1000) / 10, cmi, estTok };
  }

  function auditMultilingual(src, tgt) {
    const s = profileText(src);
    const t = profileText(tgt);
    const nums = (x) => (x.match(/\d+(?:[.,]\d+)?/g) || []).map((v) => v.replace(/,/g, "")).sort().join("|");
    const numMatch = nums(s.norm) === nums(t.norm);
    const neg = (x) => /(^|\s)(not|no|never|nahi|नहीं|नाही|न)(\s|$|[.,।])/i.test(x);
    let score = 1.0;
    const notes = [];
    if (!numMatch) { score -= 0.4; notes.push(`Numeric mismatch: [${nums(s.norm)}] vs [${nums(t.norm)}]`); }
    if (neg(s.norm) !== neg(t.norm)) { score -= 0.35; notes.push(`Negation polarity flip: source=${neg(s.norm)} vs target=${neg(t.norm)}`); }
    return { source: s, target: t, numberMatch: numMatch, parityScore: Math.max(0, Math.round(score * 100) / 100), notes };
  }

  root.LOCAL_AI_EVAL = { rankVotes, computeIaa, gradeCodeStatic, auditMultilingual };
})(window);
