"""Built-in coding-AI tool-call & code-generation envelope schemas (includes migrated ai-02 contract)."""

from __future__ import annotations

from typing import Any

from ..exceptions import PresetNotFoundError

# Migrated & upgraded from repos/ai-02/validator.py (REQUIRED = tool, severity, line, fix)
PRESET_SCHEMAS: dict[str, dict[str, Any]] = {
    "defect_report": {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Coding AI Defect Report",
        "type": "object",
        "required": ["tool", "severity", "line", "fix"],
        "additionalProperties": False,
        "properties": {
            "tool": {"type": "string", "minLength": 2, "default": "static_check"},
            "severity": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"], "default": "MEDIUM"},
            "line": {"type": "integer", "minimum": 1, "maximum": 100000, "default": 1},
            "fix": {"type": "string", "minLength": 3, "default": "Review flagged line"},
            "verified": {"type": "boolean", "default": False},
            "language": {"type": "string", "enum": ["python", "sql", "cpp", "verse", "json"], "default": "python"},
            "notes": {"type": ["string", "null"], "default": None},
        },
    },
    "sql_query_call": {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "SQL Tool-Call Envelope",
        "type": "object",
        "required": ["function", "arguments"],
        "additionalProperties": False,
        "properties": {
            "function": {"type": "string", "const": "execute_readonly_sql"},
            "arguments": {
                "type": "object",
                "required": ["dialect", "sql", "limit"],
                "additionalProperties": False,
                "properties": {
                    "dialect": {"type": "string", "enum": ["postgresql", "sqlite", "duckdb"], "default": "postgresql"},
                    "sql": {"type": "string", "minLength": 6},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
                },
            },
        },
    },
    "cpp_patch_envelope": {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "C++ Patch Proposal Envelope",
        "type": "object",
        "required": ["file_path", "bug_class", "severity", "patch_diff"],
        "properties": {
            "file_path": {"type": "string", "minLength": 3},
            "bug_class": {"type": "string", "enum": ["GC_DANGLING_PTR", "ANIM_THREAD_RACE", "SYNC_LOAD_HITCH", "RPC_FLOOD", "NULL_DEREF"]},
            "severity": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
            "patch_diff": {"type": "string", "minLength": 5},
            "tags": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
        },
    },
    "python_eval_result": {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Python Code Evaluation Verdict",
        "type": "object",
        "$defs": {
            "TestCounts": {
                "type": "object",
                "required": ["passed", "failed"],
                "properties": {
                    "passed": {"type": "integer", "minimum": 0},
                    "failed": {"type": "integer", "minimum": 0},
                },
            }
        },
        "required": ["task_id", "verdict", "tests"],
        "properties": {
            "task_id": {"type": "string", "pattern": "^[A-Z0-9_-]{3,}$"},
            "verdict": {"type": "string", "enum": ["PASS", "FAIL", "NEEDS_REVIEW"], "default": "NEEDS_REVIEW"},
            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0, "default": 0.5},
            "tests": {"$ref": "#/$defs/TestCounts"},
        },
    },
}


def get_preset_schema(name: str) -> dict[str, Any]:
    if name not in PRESET_SCHEMAS:
        raise PresetNotFoundError(f"Unknown preset schema {name!r}. Available: {', '.join(sorted(PRESET_SCHEMAS))}")
    return PRESET_SCHEMAS[name]


def list_presets() -> dict[str, dict[str, Any]]:
    return dict(PRESET_SCHEMAS)
