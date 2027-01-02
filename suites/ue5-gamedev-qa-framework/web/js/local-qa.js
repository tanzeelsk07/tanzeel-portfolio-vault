/* Pure-JS offline mirror of ue5_qa telemetry, regression CI, rubric grader, and UEFN auditor. */
window.UE5_LOCAL_QA = (() => {
  function pct(sortedAsc, p) {
    if (!sortedAsc.length) return 0;
    const rank = (p / 100) * (sortedAsc.length - 1);
    const lo = Math.floor(rank);
    const hi = Math.ceil(rank);
    if (lo === hi) return sortedAsc[lo];
    const w = rank - lo;
    return sortedAsc[lo] * (1 - w) + sortedAsc[hi] * w;
  }

  function lowPctFps(sortedDesc, frac) {
    const n = Math.max(1, Math.ceil(sortedDesc.length * frac));
    const mean = sortedDesc.slice(0, n).reduce((a, b) => a + b, 0) / n;
    return Number((1000 / Math.max(mean, 1e-6)).toFixed(2));
  }

  function classify(f) {
    const items = [
      ["GameThread", f.game_thread_ms],
      ["RenderThread", f.render_thread_ms],
      ["RHI", f.rhi_thread_ms],
      ["GPU", f.gpu_time_ms],
    ].sort((a, b) => b[1] - a[1]);
    const [top, topV] = items[0];
    const secV = items[1][1];
    if (topV <= 0) return "Balanced";
    if (topV <= 8.33 && (topV - secV) / topV <= 0.12) return "Balanced";
    if ((topV - secV) / topV <= 0.08) return "Mixed";
    return top;
  }

  function analyzeFrames(frames, buildId = "offline-trace") {
    const times = frames.map((f) => f.frame_time_ms);
    const asc = [...times].sort((a, b) => a - b);
    const desc = [...asc].reverse();
    const total = frames.length;
    const avg = times.reduce((a, b) => a + b, 0) / total;
    const p50 = pct(asc, 50);
    const p95 = pct(asc, 95);
    const p99 = pct(asc, 99);
    const hitchThresh = Math.max(16.67 * 1.25, p50 * 1.75);

    const breakdown = { GameThread: 0, RenderThread: 0, RHI: 0, GPU: 0, Mixed: 0, Balanced: 0 };
    const hitches = [];
    let over60 = 0;
    let over120 = 0;
    let gcCount = 0;
    let psoCount = 0;
    let odCount = 0;
    let maxMem = 0;
    let maxOd = 0;

    for (const f of frames) {
      if (f.frame_time_ms > 16.67) over60++;
      if (f.frame_time_ms > 8.33) over120++;
      if (f.memory_mb > maxMem) maxMem = f.memory_mb;
      if (f.overdraw_ratio > maxOd) maxOd = f.overdraw_ratio;
      const b = classify(f);
      breakdown[b]++;
      const isOd = f.overdraw_ratio > 3.5 || f.draw_calls > 2500;
      if (isOd) odCount++;
      let kind = null;
      let detail = "";
      if (f.gc_pause_ms >= 8 && f.frame_time_ms >= 16.67) {
        kind = "GC_SPIKE";
        gcCount++;
        detail = `GC pause ${f.gc_pause_ms.toFixed(1)} ms pushed frame to ${f.frame_time_ms.toFixed(2)} ms.`;
      } else if (f.pso_compiles > 0 && f.frame_time_ms >= 16.67) {
        kind = "SHADER_COMPILE";
        psoCount++;
        detail = `${f.pso_compiles} PSO compile(s) during frame (${f.frame_time_ms.toFixed(2)} ms).`;
      } else if (f.frame_time_ms >= hitchThresh) {
        kind = isOd ? "OVERDRAW_SPIKE" : "FRAME_HITCH";
        detail = isOd
          ? `Overdraw ${f.overdraw_ratio.toFixed(2)}x / ${f.draw_calls} draw calls.`
          : `Frame spike ${f.frame_time_ms.toFixed(2)} ms > ${hitchThresh.toFixed(2)} ms.`;
      }
      if (kind) hitches.push({ frame_index: f.frame_index, frame_time_ms: f.frame_time_ms, kind, dominant_thread: b, detail });
    }

    const dominant = Object.entries(breakdown).sort((a, b) => b[1] - a[1])[0][0];
    return {
      build_id: buildId,
      frame_count: total,
      avg_frame_time_ms: Number(avg.toFixed(3)),
      min_frame_time_ms: Number(asc[0].toFixed(3)),
      p50_frame_time_ms: Number(p50.toFixed(3)),
      p95_frame_time_ms: Number(p95.toFixed(3)),
      p99_frame_time_ms: Number(p99.toFixed(3)),
      max_frame_time_ms: Number(asc[total - 1].toFixed(3)),
      avg_fps: Number((1000 / avg).toFixed(2)),
      low_1_pct_fps: lowPctFps(desc, 0.01),
      low_0_1_pct_fps: lowPctFps(desc, 0.001),
      over_60_budget_count: over60,
      over_60_budget_pct: Number(((over60 / total) * 100).toFixed(2)),
      over_120_budget_count: over120,
      over_120_budget_pct: Number(((over120 / total) * 100).toFixed(2)),
      hitch_count: hitches.length,
      gc_hitch_count: gcCount,
      shader_hitch_count: psoCount,
      overdraw_spike_count: odCount,
      max_overdraw_ratio: Number(maxOd.toFixed(3)),
      peak_memory_mb: Number(maxMem.toFixed(2)),
      dominant_bottleneck: dominant,
      bottleneck_breakdown: breakdown,
      hitches,
    };
  }

  function compareBuilds(base, cand, p95FailPct = 12, hitchFail = 3) {
    const rank = { PASS: 0, WARN: 1, FAIL: 2 };
    let gate = "PASS";
    const deltas = [];
    const reasons = [];
    const bump = (s) => { if (rank[s] > rank[gate]) gate = s; };
    const pct = (a, b) => (a === 0 ? (b === 0 ? 0 : 100) : ((b - a) / Math.abs(a)) * 100);

    const checkHigher = (metric, b, c, wp, fp, unit) => {
      const dp = pct(b, c);
      let s = "PASS";
      let r = `${metric} changed by ${(c - b >= 0 ? "+" : "")}${(c - b).toFixed(2)}${unit} (${dp.toFixed(1)}%).`;
      if (dp > fp && c > b) { s = "FAIL"; r = `${metric} regressed by +${dp.toFixed(1)}% (limit ${fp}%).`; }
      else if (dp > wp && c > b) { s = "WARN"; r = `${metric} drifted by +${dp.toFixed(1)}% (warn ${wp}%).`; }
      bump(s);
      if (s !== "PASS") reasons.push(r);
      deltas.push({ metric, baseline: b, candidate: c, delta: Number((c - b).toFixed(3)), delta_pct: Number(dp.toFixed(2)), status: s, reason: r });
    };

    checkHigher("p95_frame_time_ms", base.p95_frame_time_ms, cand.p95_frame_time_ms, 5, p95FailPct, " ms");
    checkHigher("p99_frame_time_ms", base.p99_frame_time_ms, cand.p99_frame_time_ms, 5, 15, " ms");
    const fpsDrop = -pct(base.low_1_pct_fps, cand.low_1_pct_fps);
    let fs = "PASS";
    let fr = `low_1_pct_fps delta ${(cand.low_1_pct_fps - base.low_1_pct_fps).toFixed(2)} FPS.`;
    if (fpsDrop > 12 && cand.low_1_pct_fps < base.low_1_pct_fps) { fs = "FAIL"; fr = `low_1_pct_fps dropped by ${fpsDrop.toFixed(1)}%.`; }
    else if (fpsDrop > 5 && cand.low_1_pct_fps < base.low_1_pct_fps) { fs = "WARN"; fr = `low_1_pct_fps softened by ${fpsDrop.toFixed(1)}%.`; }
    bump(fs);
    if (fs !== "PASS") reasons.push(fr);
    deltas.push({ metric: "low_1_pct_fps", baseline: base.low_1_pct_fps, candidate: cand.low_1_pct_fps, delta: Number((cand.low_1_pct_fps - base.low_1_pct_fps).toFixed(2)), delta_pct: Number((-fpsDrop).toFixed(2)), status: fs, reason: fr });
    checkHigher("peak_memory_mb", base.peak_memory_mb, cand.peak_memory_mb, 8, 18, " MB");

    const hd = cand.hitch_count - base.hitch_count;
    let hs = "PASS";
    let hr = `hitch_count delta ${hd >= 0 ? "+" : ""}${hd}.`;
    if (hd >= hitchFail && hd > 0) { hs = "FAIL"; hr = `hitch_count jumped by +${hd} (limit < ${hitchFail}).`; }
    else if (hd > 0) { hs = "WARN"; hr = `hitch_count increased by +${hd}.`; }
    bump(hs);
    if (hs !== "PASS") reasons.push(hr);
    deltas.push({ metric: "hitch_count", baseline: base.hitch_count, candidate: cand.hitch_count, delta: hd, delta_pct: Number(pct(base.hitch_count, cand.hitch_count).toFixed(1)), status: hs, reason: hr });

    const od = cand.max_overdraw_ratio - base.max_overdraw_ratio;
    const ods = od > 1 ? "FAIL" : "PASS";
    const odr = ods === "FAIL" ? `max_overdraw_ratio jumped by +${od.toFixed(2)}x.` : `max_overdraw_ratio delta ${od >= 0 ? "+" : ""}${od.toFixed(2)}x.`;
    bump(ods);
    if (ods !== "PASS") reasons.push(odr);
    deltas.push({ metric: "max_overdraw_ratio", baseline: base.max_overdraw_ratio, candidate: cand.max_overdraw_ratio, delta: Number(od.toFixed(3)), delta_pct: Number(pct(base.max_overdraw_ratio, cand.max_overdraw_ratio).toFixed(1)), status: ods, reason: odr });

    return {
      gate,
      summary: gate === "PASS" ? `CI PASS: ${cand.build_id} within budgets.` : `CI ${gate}: ${reasons.length} breach(es) in ${cand.build_id}.`,
      deltas,
      reasons,
    };
  }

  function stripComments(code, lang) {
    if (lang === "verse") {
      return code.replace(/<#[\s\S]*?#>/g, (m) => m.replace(/[^\n]/g, " ")).replace(/#[^\n]*/g, (m) => " ".repeat(m.length));
    }
    return code.replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, " ")).replace(/\/\/[^\n]*/g, (m) => " ".repeat(m.length));
  }

  function gradeRubric(code, lang) {
    const rawLines = code.split(/\r?\n/);
    const clean = stripComments(code, lang);
    const cleanLines = clean.split(/\r?\n/);
    const findings = [];
    const penalties = { UE_GC_RAW_PTR: 30, UE_TICK_UNTHROTTLED: 16, UE_ANIM_THREAD_UNSAFE: 28, UE_SERVER_RPC_UNVALIDATED: 32, UE_SYNC_LOAD_STALL: 18, VERSE_UNBOUNDED_LOOP: 28, VERSE_OPTION_UNSAFE_UNWRAP: 24, VERSE_SHOP_NONATOMIC: 32 };
    const add = (rule_id, severity, line, title, remediation) => {
      findings.push({ rule_id, severity, line, title, excerpt: (rawLines[line - 1] || "").trim().slice(0, 120), remediation });
    };

    if (lang === "cpp") {
      let depth = 0, inClass = false, cDepth = 0;
      cleanLines.forEach((line, i) => {
        const s = line.trim();
        if (/^\s*class\b/.test(line) && !s.endsWith(";")) { inClass = true; cDepth = depth + (line.includes("{") ? 1 : 0); }
        const prev = cleanLines.slice(Math.max(0, i - 3), i).join("\n");
        if (inClass && depth === cDepth && cDepth >= 1 && !/\b(?:TObjectPtr|TWeakObjectPtr|TSoftObjectPtr|TSubclassOf)\s*</.test(line)) {
          if (/^\s*(?:const\s+)?(?:U[A-Z]\w*|A[A-Z]\w*)\s*\*\s*\w+/.test(line) && !/UPROPERTY/.test(prev) && !/UPROPERTY/.test(line)) {
            add("UE_GC_RAW_PTR", "CRITICAL", i + 1, "Raw UObject/AActor member pointer without GC tracking", "Use UPROPERTY() TObjectPtr<T> or TWeakObjectPtr<T>.");
          }
        }
        if (/\b(?:LoadSynchronous|StaticLoadObject)\s*\(/.test(line)) {
          add("UE_SYNC_LOAD_STALL", "MEDIUM", i + 1, "Blocking LoadSynchronous() on runtime path", "Use FStreamableManager::RequestAsyncLoad.");
        }
        depth += (line.match(/\{/g) || []).length - (line.match(/\}/g) || []).length;
        if (inClass && depth < cDepth) { inClass = false; cDepth = 0; }
      });
      if (/NativeThreadSafeUpdateAnimation/.test(clean) && /\b(?:TryGetPawnOwner|GetOwningActor|GetWorld)\s*\(|->\s*GetVelocity\s*\(/.test(clean)) {
        const ln = cleanLines.findIndex((l) => /\b(?:TryGetPawnOwner|GetOwningActor|GetWorld)\s*\(/.test(l)) + 1 || 1;
        add("UE_ANIM_THREAD_UNSAFE", "HIGH", ln, "Unsafe UObject call inside NativeThreadSafeUpdateAnimation", "Cache POD values in NativeUpdateAnimation on GameThread.");
      }
      const srvMatch = /UFUNCTION\s*\(([^)]*\bServer\b[^)]*)\)/.exec(clean);
      if (srvMatch && !srvMatch[1].includes("WithValidation")) {
        const ln = clean.slice(0, srvMatch.index).split("\n").length;
        add("UE_SERVER_RPC_UNVALIDATED", "CRITICAL", ln, "Server RPC missing WithValidation", "Add WithValidation, _Validate, and HasAuthority().");
      }
    } else {
      cleanLines.forEach((line, i) => {
        const s = line.trim();
        const indent = line.length - line.trimStart().length;
        if (s.startsWith("loop:")) {
          const body = [];
          for (let j = i + 1; j < cleanLines.length; j++) {
            if (!cleanLines[j].trim()) continue;
            if (cleanLines[j].length - cleanLines[j].trimStart().length <= indent) break;
            body.push(cleanLines[j]);
          }
          if (!/\b(?:Sleep|break|return|race)\b/.test(body.join("\n"))) {
            add("VERSE_UNBOUNDED_LOOP", "HIGH", i + 1, "loop: block without Sleep(...) or break", "Add Sleep(...) or structured race:/sync:.");
          }
        }
        if (/\b(?:set\s+)?(?:Gold|Coins|Currency|Balance)\s*-=/.test(line)) {
          const prior = cleanLines.slice(Math.max(0, i - 6), i).join("\n");
          if (!/\b(?:Gold|Coins)\s*(?:>=|<)|\bInFlight\s*\?|\bBagCount\s*</.test(prior)) {
            add("VERSE_SHOP_NONATOMIC", "CRITICAL", i + 1, "Currency mutated before validation checks", "Check InFlight?, BagCount < BagCap, and Gold >= Cost first.");
          }
        }
      });
    }

    const score = Math.max(0, 100 - findings.reduce((acc, f) => acc + (penalties[f.rule_id] || 15), 0));
    const blocking = findings.filter((f) => f.severity === "CRITICAL" || f.severity === "HIGH").length;
    const verdict = blocking > 0 || score < 70 ? "REJECT" : findings.length ? "NEEDS_REVISION" : "PASS";
    return { score, verdict, findings, blocking_count: blocking, lines_scanned: rawLines.length };
  }

  function auditUefn(req) {
    const used = Object.values(req.tiers).reduce((a, b) => a + b, 0);
    const headroom = req.ceiling_units - used;
    const util = (used / req.ceiling_units) * 100;
    const findings = [];
    let gate = "PASS";
    if (used > req.ceiling_units) { gate = "FAIL"; findings.push({ category: "MEMORY", severity: "FAIL", message: `Memory ${used.toLocaleString()} exceeds ${req.ceiling_units.toLocaleString()} ceiling.` }); }
    else if (util >= req.warning_ratio * 100) { gate = "WARN"; findings.push({ category: "MEMORY", severity: "WARN", message: `Memory utilization ${util.toFixed(1)}% exceeds warning threshold.` }); }
    else { findings.push({ category: "MEMORY", severity: "PASS", message: `Within budget (${headroom.toLocaleString()} units headroom).` }); }
    const netPct = (req.network_kbps_per_client / req.network_budget_kbps) * 100;
    if (req.network_kbps_per_client > req.network_budget_kbps) { gate = "FAIL"; findings.push({ category: "NETWORK", severity: "FAIL", message: `Bandwidth ${req.network_kbps_per_client.toFixed(1)} kbps exceeds ${req.network_budget_kbps} kbps budget.` }); }
    const overlaps = [];
    let peakVoices = 0;
    req.audio_zones.forEach((a, i) => {
      peakVoices = Math.max(peakVoices, a.max_voices);
      req.audio_zones.slice(i + 1).forEach((b) => {
        const d = Math.hypot((a.x - b.x) * 1000, (a.y - b.y) * 1000);
        if (d < a.outer + b.outer) {
          overlaps.push(`${a.id}+${b.id}`);
          peakVoices = Math.max(peakVoices, a.max_voices + b.max_voices);
        }
      });
    });
    if (peakVoices > req.max_simultaneous_voices) {
      if (gate === "PASS") gate = "WARN";
      findings.push({ category: "AUDIO", severity: "WARN", message: `Overlap peak ${peakVoices} voices exceeds ceiling ${req.max_simultaneous_voices}.` });
    }
    return { gate, used_units: used, ceiling_units: req.ceiling_units, headroom_units: headroom, utilization_pct: Number(util.toFixed(2)), network_utilization_pct: Number(netPct.toFixed(2)), audio_voice_peak: peakVoices, overlapping_zone_pairs: overlaps, findings };
  }

  return { analyzeFrames, compareBuilds, gradeRubric, auditUefn };
})();
