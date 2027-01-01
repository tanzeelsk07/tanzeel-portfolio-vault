"""Locust load-test profile for json-schema-self-healer FastAPI endpoints."""

from __future__ import annotations

import random

from locust import HttpUser, between, task

_SAMPLE_PAYLOADS = [
    '```json\n{tool: "flag_ue5_defect", severity: "CRITICAL", line: 0x2a, fix: "Guard TWeakObjectPtr",}\n```',
    '{"tol": "scan_sql_nulls", "severity": "CRITCAL", "line": "142", "fix": "Use bound placeholder", "extra": 1}',
    'Here is the output:\n{"tool": "verify_gc_ref", "severity": "HIGH", "line": 12, "fix": "Use "UPROPERTY" macro"}\n',
    'Sorry, I cannot produce structured output for this snippet.',
    '{"tool": "lint_shader_nan", "severity": "LOW", "line": 77, "fix": "Clamp denominator"}',
]

_DEFECT_SCHEMA = {
    "type": "object",
    "required": ["tool", "severity", "line", "fix"],
    "additionalProperties": False,
    "properties": {
        "tool": {"type": "string"},
        "severity": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
        "line": {"type": "integer", "minimum": 1},
        "fix": {"type": "string"},
    },
}


class HealerApiUser(HttpUser):
    wait_time = between(0.05, 0.3)

    @task(6)
    def heal_single(self) -> None:
        raw = random.choice(_SAMPLE_PAYLOADS)
        policy = random.choice(("strict", "permissive"))
        self.client.post(
            "/v1/heal",
            json={"raw": raw, "schema": _DEFECT_SCHEMA, "policy": policy, "include_diff": False, "include_patch": True},
            name="/v1/heal",
        )

    @task(2)
    def heal_batch(self) -> None:
        self.client.post(
            "/v1/heal/batch",
            json={"payloads": _SAMPLE_PAYLOADS, "schema": _DEFECT_SCHEMA, "policy": "permissive"},
            name="/v1/heal/batch",
        )

    @task(1)
    def health_check(self) -> None:
        self.client.get("/health", name="/health")
