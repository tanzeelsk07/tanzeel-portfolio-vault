# 12 Adversarial Failure Taxonomies

`src/json_healer/generator.py` models 9 recoverable and 3 unrecoverable real-world LLM corruption classes.

## Recoverable Taxonomies (9)

| ID | Description | Lexer/Parser Action | Observed `permissive` Rate |
|---|---|---|---:|
| `markdown_fence` | Closed/unclosed `` ```json `` / `` ```JSON `` fences | `strip_fence` + container close | 100.0% |
| `prose_wrapper` | Preamble/postscript surrounding JSON | `strip_prose_prefix` / `strip_prose_suffix` | 90.8% (decoy `{2.1}` trips slice) |
| `python_literals` | `True`, `False`, `None`, `undefined`, `NaN`, `Infinity` | Map to JSON literals (`NaN` → `null`) | 91.7% (`null` fails integer constraint safely) |
| `comments_and_trailing_commas` | `//`, `/* */`, `#` comments and trailing commas | Comment skip + `drop_trailing_comma` | 100.0% |
| `single_and_smart_quotes` | Single quotes, apostrophes, curly Unicode quotes | Normalize quotes and escape inner apostrophes | 100.0% |
| `bare_keys_and_hex` | Unquoted keys + `0x`, `0b`, `0o`, `+N`, `1_024` | `quote_bare_key` + integer normalization | 100.0% |
| `unescaped_inner_quote` | Embedded `"` inside string values | Lookahead inner-quote escape | 86.7% (multi-quote `printf("x=%d", v)` ambiguous) |
| `truncated_closing_brace` | Stream cutoff missing trailing `}` / `]` / fence | `close_truncated_container` | 100.0% |
| `schema_typo_and_coercion` | Key typo, enum typo, stringified number, extra key | Permissive schema healer | 65.0% (refuses `"URGNT_P0"` and `"LWO"` dist 2/3) |

## Unrecoverable Taxonomies (3)

| ID | Description | Expected Behavior | Observed Rejection |
|---|---|---|---:|
| `prose_no_json` | Pure refusal or commentary with no JSON payload | Return `status="unrecoverable"`, `PROSE_NO_JSON` | 100.0% |
| `severe_mid_key_truncation` | Cutoff mid-key (`{"tool": "x", "sever`) | Return `status="unrecoverable"`, `DANGLING_KEY` | 100.0% |
| `semantic_schema_conflict` | Valid JSON contradicting enum/bounds/types | Return `status="schema_invalid"`, `ok=false` | 100.0% |

## Why Abstention Boundaries Matter

Conservative refusal prevents **silent data fabrication**:
- `NaN` becomes `null` instead of guessing `line: 1`.
- Three-letter enum `"LWO"` (Levenshtein distance 2 from `"LOW"`, ratio `0.67 > 0.45`) is rejected rather than silently rewritten.
- Multi-quote code strings containing commas and bare tokens are rejected rather than truncated mid-expression.
