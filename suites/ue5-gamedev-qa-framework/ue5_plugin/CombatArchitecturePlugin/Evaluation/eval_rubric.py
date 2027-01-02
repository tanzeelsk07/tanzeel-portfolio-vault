"""Unified UE5 C++ and Verse rubric summary runner backed by ue5_review_cases.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CodeReviewCase:
    case_id: str
    domain: str
    severity: str
    rule_id: str
    defect: str
    expected_fix: str


def load_review_cases(path: Path | None = None) -> list[CodeReviewCase]:
    target = path or Path(__file__).with_name("ue5_review_cases.json")
    raw = json.loads(target.read_text(encoding="utf-8"))
    return [
        CodeReviewCase(
            case_id=str(item["id"]),
            domain=str(item["domain"]),
            severity=str(item["severity"]),
            rule_id=str(item["rule_id"]),
            defect=str(item["defect"]),
            expected_fix=str(item["expected_fix"]),
        )
        for item in raw["cases"]
    ]


if __name__ == "__main__":
    for case in load_review_cases():
        print(f"[{case.severity}] {case.case_id} ({case.rule_id}): {case.defect} -> {case.expected_fix}")
