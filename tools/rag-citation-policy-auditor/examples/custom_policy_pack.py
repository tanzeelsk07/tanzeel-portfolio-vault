#!/usr/bin/env python3
"""Runnable example: validate a custom Policy DSL pack before loading it in production."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rag_auditor.policies import validate_policy_pack_dict  # noqa: E402


def main() -> int:
    custom = {
        "pack_id": "fintech_disclosures",
        "name": "Fintech Lending Disclosures",
        "version": "1.0.0",
        "jurisdiction": "India (RBI Digital Lending)",
        "description": "Checks APR disclosure and cooling-off period wording.",
        "rules": [
            {
                "rule_id": "FIN_001",
                "title": "Guaranteed Approval Claim",
                "severity": "WARN",
                "category": "lending_compliance",
                "description": "Flags unconditional loan approval language.",
                "predicate": "regex",
                "patterns": ["(?i)\\b100%\\s+guaranteed\\s+loan\\s+approval\\b"],
                "remediation": "Clarify credit underwriting eligibility requirements.",
            }
        ],
    }
    pack = validate_policy_pack_dict(custom)
    print(f"Validated pack={pack.pack_id} rules={len(pack.rules)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
