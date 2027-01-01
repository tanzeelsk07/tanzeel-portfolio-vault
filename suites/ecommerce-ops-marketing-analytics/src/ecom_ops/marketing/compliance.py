"""Marketing copy compliance checker backed by YAML policy rules."""

from __future__ import annotations

import re
from pathlib import Path

from ..schemas import CopyAuditRequest, CopyAuditResponse, CopyViolation
from ..support.refund_policy import load_policy_yaml


def audit_marketing_copy(req: CopyAuditRequest, policies_dir: Path) -> CopyAuditResponse:
    """Detect fake urgency timers, unsubstantiated price claims, discount anchors, and hidden T&Cs."""
    doc = load_policy_yaml(policies_dir, "marketing_copy_compliance")
    violations: list[CopyViolation] = []
    for pat in doc.get("patterns", []):
        regex = re.compile(str(pat["regex"]), re.I)
        match = regex.search(req.text)
        if match:
            violations.append(
                CopyViolation(
                    rule_id=str(pat["id"]),
                    severity=str(pat["severity"]),
                    span=match.group(0),
                    message=str(pat["message"]),
                )
            )
    blocks = sum(1 for v in violations if v.severity == "BLOCK")
    warns = sum(1 for v in violations if v.severity == "WARN")
    return CopyAuditResponse(
        copy_id=req.copy_id,
        compliant=blocks == 0,
        block_count=blocks,
        warn_count=warns,
        violations=violations,
    )
