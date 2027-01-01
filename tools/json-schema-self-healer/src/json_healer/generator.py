"""Deterministic 12-taxonomy adversarial LLM JSON generator (9 recoverable + 3 unrecoverable)."""

from __future__ import annotations

import random
from dataclasses import dataclass

RECOVERABLE_TAXONOMIES: tuple[str, ...] = (
    "markdown_fence",
    "prose_wrapper",
    "python_literals",
    "comments_and_trailing_commas",
    "single_and_smart_quotes",
    "bare_keys_and_hex",
    "unescaped_inner_quote",
    "truncated_closing_brace",
    "schema_typo_and_coercion",
)

UNRECOVERABLE_TAXONOMIES: tuple[str, ...] = (
    "prose_no_json",
    "severe_mid_key_truncation",
    "semantic_schema_conflict",
)

ALL_TAXONOMIES: tuple[str, ...] = RECOVERABLE_TAXONOMIES + UNRECOVERABLE_TAXONOMIES

TAXONOMY_DESCRIPTIONS: dict[str, str] = {
    "markdown_fence": "JSON wrapped in fenced ```json / ``` blocks, optionally unclosed.",
    "prose_wrapper": "Conversational preamble and/or trailing commentary surrounding JSON.",
    "python_literals": "Python True/False/None, JS undefined, NaN, or Infinity literals.",
    "comments_and_trailing_commas": "C/JS //, /* */ or Python # comments plus trailing commas.",
    "single_and_smart_quotes": "Single-quoted strings/keys and curly typographic Unicode quotes.",
    "bare_keys_and_hex": "Unquoted object keys combined with 0x/0b/0o or underscore numeric literals.",
    "unescaped_inner_quote": "Unescaped double quotes embedded inside code-fix or SQL string values.",
    "truncated_closing_brace": "Streaming cutoff missing one or more closing braces/brackets or fences.",
    "schema_typo_and_coercion": "Key typos, near-miss enum typos, stringified numbers, extra keys.",
    "prose_no_json": "Pure natural-language refusal or explanation with zero JSON payload.",
    "severe_mid_key_truncation": "Stream terminated mid-key or mid-token before values were emitted.",
    "semantic_schema_conflict": "Syntactically valid JSON contradicting required types, bounds, or enums.",
}

_TOOLS = (
    "flag_ue5_defect",
    "scan_sql_nulls",
    "audit_refund_policy",
    "verify_gc_ref",
    "check_async_deadlock",
    "lint_shader_nan",
    "inspect_rpc_rate",
    "validate_token_budget",
)
_SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
_LANGUAGES = ("python", "sql", "cpp", "verse", "json")
_FIX_TEMPLATES = (
    "Guard weak pointer on line {line} before dereferencing",
    "Replace synchronous LoadObject with FStreamableManager at line {line}",
    "Bind parameterized query placeholder near line {line}",
    "Check option unwrap before indexing array at line {line}",
    "Enforce idempotency key check on retry path line {line}",
    "Clamp delta-time step to prevent NaN propagation at line {line}",
)
_PROSE_REFUSALS = (
    "I reviewed the snippet carefully and noticed a possible null dereference near the loop boundary, please refactor it.",
    "Sorry, I cannot produce the requested tool payload because the stack trace was redacted.",
    "Summary of findings: two memory leaks, one unbounded query, and missing retry jitter. No structured JSON emitted.",
    "Please share the header file before I can confirm whether the pointer lifetime is safe.",
)
_PROSE_PREAMBLES = (
    "Here is the structured audit result:",
    "Sure — below is the JSON payload you requested:",
    "Analysis complete. Tool call follows:",
    "Detected one issue (see JSON object below):",
)
_UNRECOVERABLE_CONFLICTS = (
    '{"tool": "x", "severity": "PURPLE_BANANA_UNKNOWN", "line": -999, "fix": ""}',
    '{"tool": 12345, "severity": "CATASTROPHIC_OMEGA", "line": "not-a-number", "fix": null}',
    '{"tool": "audit", "severity": "BLOCKER_9000", "line": 0, "fix": "ok", "language": "cobol"}',
    '{"tool": "a", "severity": "INFO_ONLY", "line": 9999999, "fix": "x"}',
)


@dataclass(frozen=True)
class AdversarialCase:
    case_id: str
    taxonomy: str
    expected_recoverable: bool
    raw: str
    preset: str = "defect_report"


def generate_case(idx: int, taxonomy: str, rng: random.Random, *, realistic_hard_cases: bool = True) -> AdversarialCase:
    tool = rng.choice(_TOOLS)
    sev = rng.choice(_SEVERITIES)
    line = rng.randint(1, 950)
    lang = rng.choice(_LANGUAGES)
    fix = rng.choice(_FIX_TEMPLATES).format(line=line)
    roll = rng.random()

    if taxonomy == "markdown_fence":
        if realistic_hard_cases and roll < 0.08:
            raw = f"```json\n{{\"tool\": \"{tool}\", \"severity\": \"{sev}\", \"line\": {line}, \"fix\": \"{fix}\"}}\n```"
            raw = raw.replace("}", "")  # fenced + missing brace
            raw = raw[:-4] + "\n```"
        elif roll < 0.35:
            raw = f'```JSON\n{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "{fix}", "language": "{lang}"}}\n```'
        else:
            raw = f'```json\n{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "{fix}"}}\n```'
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "prose_wrapper":
        pre = rng.choice(_PROSE_PREAMBLES)
        if realistic_hard_cases and roll < 0.10:
            # Ambiguous wrapper containing a decoy brace block in prose before the real object
            raw = f'{pre} (note: see section {{2.1}} for context)\n{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "{fix}"}}\nDone.'
        else:
            raw = f'{pre}\n{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "{fix}"}}\nLet me know if you need more details.'
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "python_literals":
        verified_lit = rng.choice(("True", "False"))
        notes_lit = rng.choice(("None", "undefined"))
        if realistic_hard_cases and roll < 0.08:
            raw = f'{{"tool": "{tool}", "severity": "{sev}", "line": NaN, "fix": "{fix}", "verified": {verified_lit}, "notes": {notes_lit}}}'
        else:
            raw = f'{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "{fix}", "verified": {verified_lit}, "notes": {notes_lit}}}'
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "comments_and_trailing_commas":
        if roll < 0.35:
            raw = (
                f'{{\n  /* generated audit output */\n  "tool": "{tool}",\n'
                f'  "severity": "{sev}",\n  "line": {line},\n  "fix": "{fix}",\n}}'
            )
        else:
            raw = (
                f'{{\n  // generated defect\n  "tool": "{tool}",\n'
                f'  "severity": "{sev}", # priority\n  "line": {line},\n  "fix": "{fix}",\n}}'
            )
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "single_and_smart_quotes":
        if realistic_hard_cases and roll < 0.12:
            raw = f"{{‘tool’: '{tool}', “severity”: '{sev}', 'line': {line}, 'fix': 'Check player's health guard at {line}'}}"
        else:
            raw = f"{{‘tool’: '{tool}', “severity”: '{sev}', 'line': {line}, 'fix': '{fix}'}}"
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "bare_keys_and_hex":
        if roll < 0.25:
            raw = f'{{tool: "{tool}", severity: "{sev}", line: 1_024, fix: "{fix}"}}'
        elif roll < 0.5:
            raw = f'{{tool: "{tool}", severity: "{sev}", line: +{line}, fix: "{fix}"}}'
        else:
            raw = f'{{tool: "{tool}", severity: "{sev}", line: 0x{line:x}, fix: "{fix}"}}'
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "unescaped_inner_quote":
        if realistic_hard_cases and roll < 0.18:
            # Multi-quote code snippet inside value string — harder disambiguation edge case
            raw = f'{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "Replace printf("x=%d", v) with "UE_LOG" call"}}'
        else:
            raw = f'{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "Use "TWeakObjectPtr" guard here"}}'
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "truncated_closing_brace":
        if realistic_hard_cases and roll < 0.10:
            raw = f'```json\n{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "{fix}'
        else:
            raw = f'```json\n{{"tool": "{tool}", "severity": "{sev}", "line": {line}, "fix": "{fix}",'
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "schema_typo_and_coercion":
        if realistic_hard_cases and roll < 0.16:
            # Distant enum typo intentionally past edit-distance threshold (0.45) to keep abstention realistic
            typo_sev = "URGNT_P0"
        else:
            typo_sev = {"CRITICAL": "CRITCAL", "HIGH": "HGH", "MEDIUM": "MEDUM", "LOW": "LWO"}[sev]
        raw = f'{{"tol": "{tool}", "severity": "{typo_sev}", "line": "{line}", "fix": "{fix}", "extra_junk": 1}}'
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, True, raw)

    if taxonomy == "prose_no_json":
        if realistic_hard_cases and roll < 0.08:
            # Refusal containing a trivial inline brace reference
            raw = "Unable to generate output; see placeholder {TBD} in the design doc before retrying."
        else:
            raw = rng.choice(_PROSE_REFUSALS)
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, False, raw)

    if taxonomy == "severe_mid_key_truncation":
        if roll < 0.5:
            raw = f'{{"tool": "{tool}", "sever'
        else:
            raw = f'{{"tool": "{tool}", "severity": "{sev}", "li'
        return AdversarialCase(f"ADV-{idx:06d}", taxonomy, False, raw)

    # semantic_schema_conflict
    if realistic_hard_cases and roll < 0.06:
        # Borderline conflict: valid enum but out-of-range integer & empty string fix
        raw = f'{{"tool": "{tool}", "severity": "{sev}", "line": 0, "fix": ""}}'
    else:
        raw = rng.choice(_UNRECOVERABLE_CONFLICTS)
    return AdversarialCase(f"ADV-{idx:06d}", "semantic_schema_conflict", False, raw)


def generate_adversarial_suite(
    *,
    per_taxonomy: int = 50,
    seed: int = 42,
    realistic_hard_cases: bool = True,
) -> list[AdversarialCase]:
    rng = random.Random(seed)
    cases: list[AdversarialCase] = []
    idx = 0
    for tax in ALL_TAXONOMIES:
        for _ in range(per_taxonomy):
            idx += 1
            cases.append(generate_case(idx, tax, rng, realistic_hard_cases=realistic_hard_cases))
    rng.shuffle(cases)
    return cases
