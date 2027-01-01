/* Client-side deterministic repair fallback matching core server semantics for offline mode */

function editDistance(a, b) {
  if (a === b) return 0;
  if (!a.length) return b.length;
  if (!b.length) return a.length;
  let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i += 1) {
    const curr = [i];
    for (let j = 1; j <= b.length; j += 1) {
      curr.push(Math.min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)));
    }
    prev = curr;
  }
  return prev[b.length];
}

function closestMatch(value, candidates, maxRatio = 0.45) {
  const vl = String(value).trim().toLowerCase();
  let best = null;
  let bestDist = Infinity;
  for (const cand of candidates) {
    const cl = cand.toLowerCase();
    if (vl === cl) return { match: cand, confidence: 0.97 };
    const d = editDistance(vl, cl);
    if (d < bestDist) {
      bestDist = d;
      best = cand;
    }
  }
  if (!best) return null;
  const maxLen = Math.max(vl.length, best.length, 1);
  if (bestDist / maxLen <= maxRatio) {
    return { match: best, confidence: Number(Math.max(0.55, 1 - bestDist / maxLen).toFixed(2)) };
  }
  return null;
}

function stripFencesAndProse(raw, trace) {
  let s = raw.replace(/\u201c|\u201d/g, '"').replace(/\u2018|\u2019/g, "'");
  if (s !== raw) {
    trace.push({ stage: "lexer", kind: "normalize_smart_quotes", path: "$", message: "Normalized typographic Unicode quotes.", confidence: 0.96 });
  }
  const fence = /```[a-zA-Z]*\s*\n([\s\S]*?)```/;
  const m = s.match(fence);
  if (m) {
    s = m[1].trim();
    trace.push({ stage: "lexer", kind: "strip_markdown_fence", path: "$", message: "Extracted JSON payload from markdown code fence.", confidence: 0.98 });
  } else if (s.trimStart().startsWith("```")) {
    s = s.replace(/^\s*```[a-zA-Z]*\s*\n?/, "").replace(/```\s*$/, "");
    trace.push({ stage: "lexer", kind: "strip_unclosed_fence", path: "$", message: "Stripped unclosed markdown code fence.", confidence: 0.92 });
  }
  const start = s.search(/[\[{]/);
  if (start === -1) {
    return { ok: false, errorCode: "PROSE_NO_JSON", message: "Input appears to be unstructured prose with no JSON payload." };
  }
  if (start > 0) {
    s = s.slice(start);
    trace.push({ stage: "lexer", kind: "trim_leading_prose", path: "$", message: "Trimmed conversational preamble before JSON marker.", confidence: 0.9 });
  }
  return { ok: true, text: s };
}

function stripCommentsAndNormalize(text, trace) {
  const before = text;
  let out = text
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/^\s*\/\/.*$/gm, "")
    .replace(/(^|\s)#[^\n"]*/gm, "$1");
  if (out !== before) {
    trace.push({ stage: "lexer", kind: "strip_comments", path: "$", message: "Removed JS/C/Python comments.", confidence: 0.95 });
  }
  // Convert single-quoted keys/strings outside double quotes
  out = out.replace(/'([^'\\]*(?:\\.[^'\\]*)*)'/g, (_, inner) => `"${inner.replace(/"/g, '\\"')}"`);
  if (out.includes("'") === false && before.includes("'")) {
    trace.push({ stage: "lexer", kind: "single_to_double_quotes", path: "$", message: "Converted single-quoted strings to double quotes.", confidence: 0.9 });
  }
  // Quote unquoted keys
  const bareReplaced = out.replace(/([{,]\s*)([A-Za-z_][A-Za-z0-9_-]*)(\s*:)/g, '$1"$2"$3');
  if (bareReplaced !== out) {
    out = bareReplaced;
    trace.push({ stage: "lexer", kind: "quote_bare_keys", path: "$", message: "Quoted bare identifier object keys.", confidence: 0.94 });
  }
  // Python/JS literals
  const litReplaced = out
    .replace(/:\s*True\b/g, ": true")
    .replace(/:\s*False\b/g, ": false")
    .replace(/:\s*None\b/g, ": null")
    .replace(/:\s*undefined\b/g, ": null")
    .replace(/:\s*0x([0-9a-fA-F]+)/g, (_, h) => `: ${parseInt(h, 16)}`);
  if (litReplaced !== out) {
    out = litReplaced;
    trace.push({ stage: "lexer", kind: "normalize_literals", path: "$", message: "Converted Python/hex literals to JSON equivalents.", confidence: 0.96 });
  }
  // Trailing commas
  const commaClean = out.replace(/,\s*([}\]])/g, "$1");
  if (commaClean !== out) {
    out = commaClean;
    trace.push({ stage: "parser", kind: "drop_trailing_comma", path: "$", message: "Removed trailing commas before closing delimiters.", confidence: 0.96 });
  }
  return out;
}

function escapeInnerQuotes(s) {
  let out = "";
  let inStr = false;
  for (let i = 0; i < s.length; i += 1) {
    const ch = s[i];
    if (ch === "\\" && inStr && i + 1 < s.length) {
      out += ch + s[i + 1];
      i += 1;
      continue;
    }
    if (ch === '"') {
      if (!inStr) {
        inStr = true;
        out += ch;
      } else {
        const rest = s.slice(i + 1).trimStart();
        if (rest === "" || [",", "}", "]", ":"].includes(rest[0])) {
          inStr = false;
          out += ch;
        } else {
          out += '\\"';
        }
      }
    } else {
      out += ch;
    }
  }
  return out;
}

function autoCloseBrackets(text, trace) {
  if (/,\s*$/.test(text.trimEnd())) {
    text = text.trimEnd().slice(0, -1);
    trace.push({ stage: "parser", kind: "drop_trailing_comma", path: "$", message: "Dropped dangling trailing comma at EOF.", confidence: 0.92 });
  }
  const stack = [];
  let inStr = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (ch === "\\" && inStr) {
      i += 1;
      continue;
    }
    if (ch === '"') inStr = !inStr;
    if (!inStr) {
      if (ch === "{") stack.push("}");
      else if (ch === "[") stack.push("]");
      else if ((ch === "}" || ch === "]") && stack.length && stack[stack.length - 1] === ch) stack.pop();
    }
  }
  if (inStr) return { ok: false, errorCode: "DANGLING_KEY", message: "Stream ended mid-string or mid-key." };
  if (stack.length) {
    trace.push({ stage: "parser", kind: "close_truncated_container", path: "$", message: `Inserted ${stack.length} missing closing delimiter(s).`, confidence: 0.86 });
    text += stack.reverse().join("");
  }
  return { ok: true, text };
}

function validateSimple(value, schema, root = schema, path = "$") {
  const errors = [];
  if (!schema || typeof schema !== "object") return errors;
  if (schema.$ref && schema.$ref.startsWith("#/")) {
    const resolved = schema.$ref.slice(2).split("/").reduce((acc, p) => acc?.[p], root);
    return resolved ? validateSimple(value, resolved, root, path) : [`${path}: unresolved $ref ${schema.$ref}`];
  }
  if (schema.const !== undefined && value !== schema.const) {
    errors.push(`${path}: expected const ${JSON.stringify(schema.const)}`);
  }
  if (schema.enum && !schema.enum.includes(value)) {
    errors.push(`${path}: value ${JSON.stringify(value)} not in enum`);
  }
  if (schema.type) {
    const types = Array.isArray(schema.type) ? schema.type : [schema.type];
    const ok = types.some((t) => {
      if (t === "null") return value === null;
      if (t === "integer") return typeof value === "number" && Number.isInteger(value);
      if (t === "number") return typeof value === "number";
      if (t === "array") return Array.isArray(value);
      if (t === "object") return value !== null && typeof value === "object" && !Array.isArray(value);
      return typeof value === t;
    });
    if (!ok) {
      errors.push(`${path}: expected type ${types.join("|")}`);
      return errors;
    }
  }
  if (typeof value === "string" && schema.minLength !== undefined && value.length < schema.minLength) {
    errors.push(`${path}: length < minLength ${schema.minLength}`);
  }
  if (typeof value === "string" && schema.pattern && !new RegExp(schema.pattern).test(value)) {
    errors.push(`${path}: does not match pattern ${schema.pattern}`);
  }
  if (typeof value === "number") {
    if (schema.minimum !== undefined && value < schema.minimum) errors.push(`${path}: ${value} < minimum ${schema.minimum}`);
    if (schema.maximum !== undefined && value > schema.maximum) errors.push(`${path}: ${value} > maximum ${schema.maximum}`);
  }
  if (Array.isArray(value)) {
    if (schema.uniqueItems) {
      const seen = new Set(value.map((v) => JSON.stringify(v)));
      if (seen.size !== value.length) errors.push(`${path}: duplicate items violate uniqueItems`);
    }
    if (schema.items) {
      value.forEach((v, idx) => errors.push(...validateSimple(v, schema.items, root, `${path}[${idx}]`)));
    }
  }
  if (value && typeof value === "object" && !Array.isArray(value)) {
    const props = schema.properties || {};
    for (const req of schema.required || []) {
      if (!(req in value)) errors.push(`${path}: missing required property '${req}'`);
    }
    if (schema.additionalProperties === false) {
      for (const k of Object.keys(value)) {
        if (!(k in props)) errors.push(`${path}: unexpected additional property '${k}'`);
      }
    }
    for (const [k, v] of Object.entries(value)) {
      if (k in props) errors.push(...validateSimple(v, props[k], root, `${path}.${k}`));
    }
  }
  return errors;
}

function healSchema(value, schema, root, path, trace) {
  if (!schema || typeof schema !== "object") return value;
  if (schema.$ref && schema.$ref.startsWith("#/")) {
    const resolved = schema.$ref.slice(2).split("/").reduce((acc, p) => acc?.[p], root);
    return resolved ? healSchema(value, resolved, root, path, trace) : value;
  }
  if (schema.type === "integer" && typeof value === "string" && /^-?\d+$/.test(value.trim())) {
    trace.push({ stage: "schema_healer", kind: "coerce_int", path, message: `Coerced '${value}' -> ${parseInt(value, 10)}`, confidence: 0.88 });
    value = parseInt(value, 10);
  }
  if (schema.type === "number" && typeof value === "string" && value.trim() !== "" && !Number.isNaN(Number(value))) {
    trace.push({ stage: "schema_healer", kind: "coerce_number", path, message: `Coerced '${value}' -> ${Number(value)}`, confidence: 0.88 });
    value = Number(value);
  }
  if (Array.isArray(schema.enum) && typeof value === "string" && !schema.enum.includes(value)) {
    const m = closestMatch(value, schema.enum.filter((e) => typeof e === "string"));
    if (m) {
      trace.push({ stage: "schema_healer", kind: "fuzzy_enum_match", path, message: `Mapped '${value}' -> '${m.match}'`, confidence: m.confidence });
      value = m.match;
    }
  }
  if (Array.isArray(value) && schema.uniqueItems) {
    const seen = new Set();
    const dedup = [];
    for (const item of value) {
      const k = JSON.stringify(item);
      if (!seen.has(k)) {
        seen.add(k);
        dedup.push(item);
      }
    }
    if (dedup.length !== value.length) {
      trace.push({ stage: "schema_healer", kind: "dedupe_array", path, message: "Deduplicated items for uniqueItems.", confidence: 0.91 });
      value = dedup;
    }
  }
  if (value && typeof value === "object" && !Array.isArray(value) && schema.properties) {
    const props = schema.properties;
    const next = { ...value };
    for (const k of Object.keys(next)) {
      if (!(k in props)) {
        const missing = Object.keys(props).filter((p) => !(p in next));
        const m = closestMatch(k, missing);
        if (m) {
          trace.push({ stage: "schema_healer", kind: "relocate_typo_key", path: `${path}.${m.match}`, message: `Renamed typo key '${k}' -> '${m.match}'`, confidence: m.confidence });
          next[m.match] = next[k];
          delete next[k];
        } else if (schema.additionalProperties === false) {
          trace.push({ stage: "schema_healer", kind: "drop_additional_property", path: `${path}.${k}`, message: `Removed disallowed key '${k}'`, confidence: 0.8 });
          delete next[k];
        }
      }
    }
    for (const [k, ps] of Object.entries(props)) {
      if (k in next) next[k] = healSchema(next[k], ps, root, `${path}.${k}`, trace);
    }
    return next;
  }
  return value;
}

function buildPatch(orig, healed, prefix = "") {
  const ops = [];
  if (JSON.stringify(orig) === JSON.stringify(healed)) return ops;
  if (orig && healed && typeof orig === "object" && typeof healed === "object" && !Array.isArray(orig) && !Array.isArray(healed)) {
    for (const k of Object.keys(orig)) {
      const esc = k.replace(/~/g, "~0").replace(/\//g, "~1");
      if (!(k in healed)) ops.push({ op: "remove", path: `${prefix}/${esc}` });
      else ops.push(...buildPatch(orig[k], healed[k], `${prefix}/${esc}`));
    }
    for (const k of Object.keys(healed)) {
      const esc = k.replace(/~/g, "~0").replace(/\//g, "~1");
      if (!(k in orig)) ops.push({ op: "add", path: `${prefix}/${esc}`, value: healed[k] });
    }
    return ops;
  }
  ops.push({ op: "replace", path: prefix || "", value: healed });
  return ops;
}

export function healLocally(raw, schema, policy = "strict") {
  const t0 = performance.now();
  const trace = [];
  const stripped = stripFencesAndProse(raw, trace);
  if (!stripped.ok) {
    return {
      ok: false,
      status: "unrecoverable",
      policy,
      confidence: 0,
      repairs: trace.map((t) => t.kind),
      trace: trace.map((t, i) => ({ step: i + 1, ...t })),
      parse_error: stripped.message,
      diagnostics: [{ code: stripped.errorCode, severity: "ERROR", line: 1, column: 1, message: stripped.message, recoverable: false }],
      schema_errors: [],
      parsed: null,
      repaired_text: "",
      patch: [],
      diff: "",
      processing_ms: Number((performance.now() - t0).toFixed(3))
    };
  }
  let candidate = stripCommentsAndNormalize(stripped.text, trace);
  let parsed;
  try {
    parsed = JSON.parse(candidate);
  } catch {
    const escaped = escapeInnerQuotes(candidate);
    if (escaped !== candidate) {
      trace.push({ stage: "lexer", kind: "escape_inner_quotes", path: "$", message: "Escaped unescaped inner quotes inside string literal.", confidence: 0.85 });
      candidate = escaped;
    }
    const closed = autoCloseBrackets(candidate, trace);
    if (!closed.ok) {
      return {
        ok: false,
        status: "unrecoverable",
        policy,
        confidence: 0,
        repairs: trace.map((t) => t.kind),
        trace: trace.map((t, i) => ({ step: i + 1, ...t })),
        parse_error: closed.message,
        diagnostics: [{ code: closed.errorCode, severity: "ERROR", line: 1, column: 1, message: closed.message, recoverable: false }],
        schema_errors: [],
        parsed: null,
        repaired_text: "",
        patch: [],
        diff: "",
        processing_ms: Number((performance.now() - t0).toFixed(3))
      };
    }
    candidate = closed.text;
    try {
      parsed = JSON.parse(candidate);
    } catch (err) {
      const msg = String(err.message || err);
      return {
        ok: false,
        status: "unrecoverable",
        policy,
        confidence: 0,
        repairs: trace.map((t) => t.kind),
        trace: trace.map((t, i) => ({ step: i + 1, ...t })),
        parse_error: msg,
        diagnostics: [{ code: "UNRECOVERABLE_SYNTAX", severity: "ERROR", line: 1, column: 1, message: msg, recoverable: false }],
        schema_errors: [],
        parsed: null,
        repaired_text: "",
        patch: [],
        diff: "",
        processing_ms: Number((performance.now() - t0).toFixed(3))
      };
    }
  }
  const beforeSchema = JSON.parse(JSON.stringify(parsed));
  let finalVal = parsed;
  if (schema && policy === "permissive") {
    finalVal = healSchema(finalVal, schema, schema, "$", trace);
  }
  const schemaErrors = schema ? validateSimple(finalVal, schema) : [];
  const ok = schemaErrors.length === 0;
  const status = !ok ? "schema_invalid" : trace.length ? "repaired" : "valid";
  const avgConf = trace.length ? trace.reduce((s, t) => s + t.confidence, 0) / trace.length : 1;
  const conf = ok ? (trace.length ? Math.max(0.5, Math.min(0.99, avgConf - Math.min(0.28, (trace.length - 1) * 0.025))) : 1.0) : Math.min(0.49, avgConf * 0.4);
  const pretty = JSON.stringify(finalVal, null, 2);
  let rawObj = beforeSchema;
  try {
    rawObj = JSON.parse(raw);
  } catch { /* fallback to parsed */ }
  return {
    ok,
    status,
    policy,
    confidence: Number(conf.toFixed(4)),
    repairs: trace.map((t) => t.kind),
    trace: trace.map((t, i) => ({ step: i + 1, ...t })),
    parse_error: null,
    diagnostics: [],
    schema_errors: schemaErrors,
    parsed: finalVal,
    repaired_text: pretty,
    patch: buildPatch(rawObj, finalVal),
    diff: `--- input.raw\n+++ output.json\n${raw.split("\n").map((l) => `- ${l}`).join("\n")}\n${pretty.split("\n").map((l) => `+ ${l}`).join("\n")}`,
    processing_ms: Number((performance.now() - t0).toFixed(3))
  };
}
