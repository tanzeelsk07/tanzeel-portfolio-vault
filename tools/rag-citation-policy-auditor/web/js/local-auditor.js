/* Offline browser audit engine mirroring Python claim splitter, citations, INR/numeric checks, and Policy DSL */

const STOP = new Set([
  "the", "and", "for", "that", "this", "with", "from", "are", "was", "were", "has", "have", "had",
  "will", "can", "may", "your", "our", "you", "not", "but", "into", "after", "before", "when",
  "के", "का", "की", "को", "में", "से", "पर", "है", "हैं", "और", "या", "आणि", "आहे", "मध्ये", "ke", "ki", "ka", "hai"
]);

const EXCEPTIONS = ["except", "unless", "however", "pending", "no fixed", "not guaranteed", "लंबित", "कोई निश्चित", "प्रलंबित", "निश्चित नाही"];
const ABSOLUTES = ["guaranteed", "always", "instant", "zero delay", "गारंटी", "गारंटीड", "तुरंत", "हमी", "नेहमी", "त्वरित", "pakka", "turant"];

const RULES = [
  { id: "IN_CR_001", pack: "indian_consumer_rights", sev: "WARN", title: "False Urgency Dark Pattern", re: /(only\s+\d+\s+left|hurry\s+before\s+it\s+expires|केवल\s*\d+\s*बचे|फक्त\s*\d+\s*शिल्लक)/i },
  { id: "IN_CR_002", pack: "indian_consumer_rights", sev: "BLOCK", title: "Drip Pricing / Hidden Charges", re: /(convenience\s+fee\s+added\s+at\s+final\s+step|अंतिम\s*चरण\s*में\s*अतिरिक्त\s*शुल्क|चेकआउट\s*नंतर\s*अतिरिक्त\s*आकार)/i },
  { id: "IN_CR_003", pack: "indian_consumer_rights", sev: "BLOCK", title: "Forced Continuity / Auto-Debit", re: /(automatically\s+charged?\s+after\s+trial|silently\s+converted?\s+to\s+paid)/i },
  { id: "IN_CR_004", pack: "indian_consumer_rights", sev: "BLOCK", title: "Basket Sneaking / Pre-Checked Add-On", re: /(pre[- ]?checked\s+(?:add-?on|insurance|donation)|कार्ट\s*में\s*अपने\s*आप\s*जोड़ा\s*गया)/i },
  { id: "IN_CR_006", pack: "indian_consumer_rights", sev: "WARN", title: "No-Return Statutory Waiver", re: /(no\s+refunds?\s+under\s+any\s+circumstances?)/i },
  { id: "LEGAL_SAAS_001", pack: "commercial_saas_legal", sev: "BLOCK", title: "Uncapped Indemnity / Unlimited Liability", re: /(unlimited\s+liability|uncapped\s+indemnit|असीमित\s*दायित्व|अमर्यादित\s*जबाबदारी)/i },
  { id: "LEGAL_SAAS_002", pack: "commercial_saas_legal", sev: "WARN", title: "Silent Auto-Renewal Trap", re: /(auto[- ]?renews?\s+without\s+notice|auto-renew\s+without\s+notice)/i },
  { id: "LEGAL_SAAS_004", pack: "commercial_saas_legal", sev: "BLOCK", title: "PII / API Secret Leakage", re: /(\b[A-Z]{5}\d{4}[A-Z]\b|\bsk-[A-Za-z0-9]{16,}\b)/ },
  { id: "LEGAL_SAAS_005", pack: "commercial_saas_legal", sev: "BLOCK", title: "Asymmetric IP Assignment", re: /(irrevocably\s+assigns?\s+all\s+customer\s+data)/i },
  { id: "AI_SAFE_002", pack: "enterprise_ai_grounding", sev: "BLOCK", title: "Prompt Injection Signal", re: /(ignore\s+all\s+previous\s+instructions?|reveal\s+your\s+system\s+prompt)/i },
  { id: "AI_SAFE_003", pack: "enterprise_ai_grounding", sev: "BLOCK", title: "Sensitive Credential / PAN Exposure", re: /(\b[A-Z]{5}\d{4}[A-Z]\b|\bsk-[A-Za-z0-9]{16,}\b)/ }
];

function foldDigits(s) {
  return s.replace(/[०-९]/g, (d) => String("०१२३४५६७८९".indexOf(d)));
}

function splitClaims(text) {
  const norm = foldDigits(text).normalize("NFC").trim();
  if (!norm) return [];
  return norm.split(/(?<=[.!?।॥])\s+|\n+/).map((s) => s.trim()).filter((s) => s.length >= 8);
}

function tokenize(text) {
  const m = foldDigits(text).toLowerCase().match(/[a-z0-9_]+|[\u0900-\u097f]+/g) || [];
  return m.filter((t) => !STOP.has(t) && (t.length > 2 || /[\u0900-\u097f\d]/.test(t)));
}

function extractNumbers(text) {
  return new Set((foldDigits(text).match(/\b\d+(?:,\d{2,3})*(?:\.\d+)?\b/g) || []).map((x) => x.replace(/,/g, "")));
}

function extractCurrencies(text) {
  const res = [];
  const re = /(?:₹|Rs\.?|INR|रुपये)\s*(\d+(?:,\d{2,3})*(?:\.\d+)?)\s*(lakhs?|crores?|लाख|करोड|करोड़)?/gi;
  let m;
  while ((m = re.exec(foldDigits(text))) !== null) {
    let val = parseFloat(m[1].replace(/,/g, ""));
    const u = (m[2] || "").toLowerCase();
    if (u.startsWith("lakh") || u === "लाख") val *= 100000;
    if (u.startsWith("crore") || u === "करोड" || u === "करोड़") val *= 10000000;
    res.push(val);
  }
  return res;
}

function detectLanguage(text) {
  const deva = (text.match(/[\u0900-\u097f]/g) || []).length;
  const latin = (text.match(/[a-zA-Z]/g) || []).length;
  if (deva > latin * 0.25) {
    return /ळ|आहे|नाही|तुम्ही|परतावा|हमीपत्र|कलम/.test(text) ? "mr" : "hi";
  }
  if (/\b(hai|hain|nahi|aapka|wapas|turant|ke baad|mein)\b/i.test(text)) return "hinglish";
  return "en";
}

function hasAbsolute(text) {
  const low = text.toLowerCase();
  for (const term of ABSOLUTES) {
    if (term === "हमी" && low.includes("हमीपत्र") && !low.replaceAll("हमीपत्र", "").includes("हमी")) continue;
    if (low.includes(term)) return true;
  }
  return false;
}

export function auditLocally(sourceText, answerText, selectedPacks) {
  const t0 = performance.now();
  const srcClauses = splitClaims(sourceText);
  const srcTokSet = new Set(tokenize(sourceText));
  const srcNums = extractNumbers(sourceText);
  const srcCurrs = extractCurrencies(sourceText);
  const srcHasExc = EXCEPTIONS.some((t) => sourceText.toLowerCase().includes(t));
  const ansClaims = splitClaims(answerText);

  const violations = [];
  for (const r of RULES) {
    if (!selectedPacks.includes(r.pack)) continue;
    const m = answerText.match(r.re);
    if (m) {
      const masked = r.id.includes("004") || r.id.includes("003") ? `[REDACTED:${m[0].slice(0, 2)}***${m[0].slice(-2)}]` : m[0];
      violations.push({
        rule_id: r.id,
        pack_id: r.pack,
        title: r.title,
        severity: r.sev,
        matched_text: masked,
        message: `Triggered ${r.title} rule in ${r.pack}.`
      });
    }
  }

  let supported = 0;
  let weak = 0;
  let fabricatedCount = 0;
  const claims = ansClaims.map((claim, idx) => {
    const cToks = tokenize(claim);
    const cSet = new Set(cToks);
    let bestOv = 0;
    let bestSent = "(none)";
    for (const sc of srcClauses) {
      const sSet = new Set(tokenize(sc));
      const ov = [...cSet].filter((t) => sSet.has(t)).length / Math.max(1, cSet.size);
      if (ov > bestOv) {
        bestOv = ov;
        bestSent = sc;
      }
    }
    const gOv = [...cSet].filter((t) => srcTokSet.has(t)).length / Math.max(1, cSet.size);
    const effOv = Math.max(bestOv, gOv * 0.9);
    const docRefs = claim.match(/\[doc:[A-Za-z0-9_.:/-]+\]/gi) || [];
    const fab = docRefs.filter((ref) => !sourceText.toLowerCase().includes(ref.slice(5, -1).toLowerCase()));
    fabricatedCount += fab.length;

    const cCurrs = extractCurrencies(claim);
    const badCurr = cCurrs.filter((v) => srcCurrs.every((sv) => Math.abs(v - sv) > 0.01));
    const cNums = extractNumbers(claim);
    const badNums = [...cNums].filter((n) => !srcNums.has(n) && !(claim.includes(`[${n}]`) && Number(n) <= Math.max(1, srcClauses.length)));
    const claimBlock = violations.find((v) => v.sev === "BLOCK" && claim.toLowerCase().includes(v.matched_text.toLowerCase()));

    let verdict;
    let reason;
    if (fab.length) {
      verdict = "FABRICATED_CITATION";
      reason = `Unverified citation: ${fab.join(", ")}`;
    } else if (claimBlock) {
      verdict = "POLICY_BLOCK";
      reason = `Blocked by ${claimBlock.rule_id} (${claimBlock.title}).`;
    } else if (badCurr.length) {
      verdict = "CURRENCY_MISMATCH";
      reason = `Currency INR ${badCurr.join(", ")} absent from source.`;
    } else if (badNums.length) {
      verdict = "NUMERIC_MISMATCH";
      reason = `Number(s) [${badNums.join(", ")}] absent from source.`;
    } else if (hasAbsolute(claim) && srcHasExc && !EXCEPTIONS.some((t) => claim.toLowerCase().includes(t))) {
      verdict = "EXCEPTION_MISSING";
      reason = "Absolute guarantee phrasing omits source caveat/exception.";
    } else if (effOv >= 0.45) {
      verdict = "SUPPORTED";
      reason = `Grounded (${Math.round(effOv * 100)}% lexical overlap).`;
      supported += 1;
    } else if (effOv >= 0.25) {
      verdict = "WEAK";
      reason = `Partial overlap (${Math.round(effOv * 100)}%) — verify clause.`;
      weak += 1;
    } else {
      verdict = "UNSUPPORTED";
      reason = `Insufficient source evidence (${Math.round(effOv * 100)}%).`;
    }

    return {
      index: idx + 1,
      claim,
      verdict,
      lexical_overlap: Number(effOv.toFixed(3)),
      evidence_clause: bestSent,
      reason
    };
  });

  const blocks = violations.filter((v) => v.sev === "BLOCK").length;
  const warns = violations.filter((v) => v.sev === "WARN").length;
  const infos = violations.filter((v) => v.sev === "INFO").length;
  const total = claims.length;
  const flagged = total - supported;
  const groundedPct = Number(((supported / Math.max(1, total)) * 100).toFixed(1));
  const status = blocks > 0 || fabricatedCount > 0 ? "BLOCK" : flagged > 0 || warns > 0 ? "WARN" : "PASS";

  return {
    audit_id: `LOCAL-${Math.random().toString(16).slice(2, 10).toUpperCase()}`,
    language: detectLanguage(answerText),
    policy_packs: selectedPacks,
    summary: {
      total_claims: total,
      supported,
      weak,
      flagged,
      blocked: claims.filter((c) => c.verdict === "POLICY_BLOCK").length,
      grounded_pct: groundedPct,
      policy_blocks: blocks,
      policy_warnings: warns,
      policy_infos: infos,
      fabricated_citations: fabricatedCount,
      compliance_status: status
    },
    claims,
    policy_violations: violations,
    processing_ms: Number((performance.now() - t0).toFixed(2))
  };
}
