/* Built-in schema presets, realistic adversarial fixtures, and measured benchmark snapshot */

export const PRESET_SCHEMAS = {
  defect_report: {
    $schema: "https://json-schema.org/draft/2020-12/schema",
    title: "Coding AI Defect Report",
    type: "object",
    required: ["tool", "severity", "line", "fix"],
    additionalProperties: false,
    properties: {
      tool: { type: "string", minLength: 2, default: "static_check" },
      severity: { type: "string", enum: ["CRITICAL", "HIGH", "MEDIUM", "LOW"], default: "MEDIUM" },
      line: { type: "integer", minimum: 1, maximum: 100000, default: 1 },
      fix: { type: "string", minLength: 3, default: "Review flagged line" },
      verified: { type: "boolean", default: false },
      language: { type: "string", enum: ["python", "sql", "cpp", "verse", "json"], default: "python" },
      notes: { type: ["string", "null"], default: null }
    }
  },
  sql_query_call: {
    $schema: "https://json-schema.org/draft/2020-12/schema",
    title: "SQL Tool-Call Envelope",
    type: "object",
    required: ["function", "arguments"],
    additionalProperties: false,
    properties: {
      function: { type: "string", const: "execute_readonly_sql" },
      arguments: {
        type: "object",
        required: ["dialect", "sql", "limit"],
        additionalProperties: false,
        properties: {
          dialect: { type: "string", enum: ["postgresql", "sqlite", "duckdb"], default: "postgresql" },
          sql: { type: "string", minLength: 6 },
          limit: { type: "integer", minimum: 1, maximum: 1000, default: 100 }
        }
      }
    }
  },
  cpp_patch_envelope: {
    $schema: "https://json-schema.org/draft/2020-12/schema",
    title: "C++ Patch Proposal Envelope",
    type: "object",
    required: ["file_path", "bug_class", "severity", "patch_diff"],
    properties: {
      file_path: { type: "string", minLength: 3 },
      bug_class: {
        type: "string",
        enum: ["GC_DANGLING_PTR", "ANIM_THREAD_RACE", "SYNC_LOAD_HITCH", "RPC_FLOOD", "NULL_DEREF"]
      },
      severity: { type: "string", enum: ["CRITICAL", "HIGH", "MEDIUM", "LOW"] },
      patch_diff: { type: "string", minLength: 5 },
      tags: { type: "array", items: { type: "string" }, uniqueItems: true }
    }
  },
  python_eval_result: {
    $schema: "https://json-schema.org/draft/2020-12/schema",
    title: "Python Code Evaluation Verdict",
    type: "object",
    $defs: {
      TestCounts: {
        type: "object",
        required: ["passed", "failed"],
        properties: {
          passed: { type: "integer", minimum: 0 },
          failed: { type: "integer", minimum: 0 }
        }
      }
    },
    required: ["task_id", "verdict", "tests"],
    properties: {
      task_id: { type: "string", pattern: "^[A-Z0-9_-]{3,}$" },
      verdict: { type: "string", enum: ["PASS", "FAIL", "NEEDS_REVIEW"], default: "NEEDS_REVIEW" },
      confidence: { type: "number", minimum: 0.0, maximum: 1.0, default: 0.5 },
      tests: { $ref: "#/$defs/TestCounts" }
    }
  }
};

export const SAMPLE_CASES = [
  {
    id: "fenced_pythonic",
    label: "Markdown + Python literals",
    preset: "defect_report",
    policy: "strict",
    raw: "```json\n// static analysis output\n{\n  tool: 'flag_ue5_defect',\n  severity: 'CRITICAL',\n  line: 0x2a,\n  fix: 'Guard TWeakObjectPtr before deref',\n  verified: True,\n  notes: None,\n}\n```"
  },
  {
    id: "schema_typo",
    label: "Key typo + coercion (permissive)",
    preset: "defect_report",
    policy: "permissive",
    raw: "{\n  \"tol\": \"scan_sql_nulls\",\n  \"severity\": \"CRITCAL\",\n  \"line\": \"148\",\n  \"fix\": \"Bind parameterized placeholder\",\n  \"extra_junk\": 1\n}"
  },
  {
    id: "unescaped_quote",
    label: "Unescaped inner quotes",
    preset: "defect_report",
    policy: "strict",
    raw: "Here is the structured audit result:\n{\"tool\": \"verify_gc_ref\", \"severity\": \"HIGH\", \"line\": 84, \"fix\": \"Use \"TWeakObjectPtr\" guard here\"}\nLet me know if you need more details."
  },
  {
    id: "truncated_stream",
    label: "Truncated closing brace",
    preset: "defect_report",
    policy: "strict",
    raw: "```json\n{\"tool\": \"inspect_rpc_rate\", \"severity\": \"MEDIUM\", \"line\": 212, \"fix\": \"Throttle Server_Fire RPC\","
  },
  {
    id: "smart_quotes",
    label: "Smart Unicode quotes",
    preset: "sql_query_call",
    policy: "permissive",
    raw: "{‘function’: 'execute_readonly_sql', “arguments”: {dialect: 'postgreSQL', sql: 'SELECT id FROM ledger LIMIT 5', limit: '5',}}"
  },
  {
    id: "cpp_unique_tags",
    label: "C++ patch + duplicate tags",
    preset: "cpp_patch_envelope",
    policy: "permissive",
    raw: "/* patch envelope */\n{\n  \"file_path\": \"Source/Combat/Weapon.cpp\",\n  \"bug_class\": \"GC_DANGLING_PTR\",\n  \"severity\": \"CRITICAL\",\n  \"patch_diff\": \"- AActor* Target;\\n+ TWeakObjectPtr<AActor> Target;\",\n  \"tags\": [\"gc\", \"gc\", \"combat\"],\n}"
  },
  {
    id: "prose_no_json",
    label: "Unrecoverable prose refusal",
    preset: "defect_report",
    policy: "permissive",
    raw: "Sorry, I cannot produce the requested tool payload because the stack trace was redacted."
  },
  {
    id: "mid_key_cutoff",
    label: "Unrecoverable mid-key cutoff",
    preset: "defect_report",
    policy: "permissive",
    raw: "{\"tool\": \"flag_ue5_defect\", \"sever"
  },
  {
    id: "semantic_conflict",
    label: "Semantic schema conflict",
    preset: "defect_report",
    policy: "permissive",
    raw: "{\"tool\": \"x\", \"severity\": \"PURPLE_BANANA_UNKNOWN\", \"line\": -999, \"fix\": \"\"}"
  }
];

export const BENCHMARK_SNAPSHOT = [
  { taxonomy: "markdown_fence", recoverable: true, strict: 100.0, permissive: 100.0 },
  { taxonomy: "prose_wrapper", recoverable: true, strict: 90.8, permissive: 90.8 },
  { taxonomy: "python_literals", recoverable: true, strict: 91.7, permissive: 91.7 },
  { taxonomy: "comments_and_trailing_commas", recoverable: true, strict: 100.0, permissive: 100.0 },
  { taxonomy: "single_and_smart_quotes", recoverable: true, strict: 100.0, permissive: 100.0 },
  { taxonomy: "bare_keys_and_hex", recoverable: true, strict: 100.0, permissive: 100.0 },
  { taxonomy: "unescaped_inner_quote", recoverable: true, strict: 86.7, permissive: 86.7 },
  { taxonomy: "truncated_closing_brace", recoverable: true, strict: 100.0, permissive: 100.0 },
  { taxonomy: "schema_typo_and_coercion", recoverable: true, strict: 0.0, permissive: 65.0 },
  { taxonomy: "prose_no_json", recoverable: false, strict: 0.0, permissive: 0.0 },
  { taxonomy: "severe_mid_key_truncation", recoverable: false, strict: 0.0, permissive: 0.0 },
  { taxonomy: "semantic_schema_conflict", recoverable: false, strict: 0.0, permissive: 0.0 }
];
