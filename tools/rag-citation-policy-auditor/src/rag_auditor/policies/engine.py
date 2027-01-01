"""Configurable YAML/JSON Legal & Consumer Rights Policy DSL engine."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from ..exceptions import PolicyNotFoundError, PolicyValidationError
from ..grounding.citations import extract_citations
from ..multilingual.splitter import ClaimSpan
from ..schemas import PolicyPackDef, PolicyRuleDef, PolicyViolation

_PII_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("AADHAAR", re.compile(r"\b[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}\b")),
    ("API_KEY", re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b")),
    ("BEARER_TOKEN", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{20,}\b")),
)


def validate_policy_pack_dict(raw: dict[str, Any]) -> PolicyPackDef:
    """Validate a raw dict against the strict PolicyPackDef schema and compile regexes."""
    try:
        pack = PolicyPackDef.model_validate(raw)
    except ValidationError as exc:
        raise PolicyValidationError(f"Invalid policy pack schema: {exc}") from exc
    for rule in pack.rules:
        for pat in rule.patterns:
            try:
                re.compile(pat)
            except re.error as exc:
                raise PolicyValidationError(f"Invalid regex in rule {rule.rule_id}: {exc}") from exc
    return pack


def load_policy_packs(policies_dir: Path) -> dict[str, PolicyPackDef]:
    """Load all YAML and JSON policy packs from a directory."""
    packs: dict[str, PolicyPackDef] = {}
    if not policies_dir.is_dir():
        return packs
    for path in sorted(policies_dir.iterdir()):
        if path.suffix.lower() in {".yaml", ".yml"}:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        elif path.suffix.lower() == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
        else:
            continue
        if not isinstance(data, dict):
            raise PolicyValidationError(f"Policy file {path.name} must contain a mapping object.")
        pack = validate_policy_pack_dict(data)
        packs[pack.pack_id] = pack
    return packs


class PolicyEngine:
    """Evaluates loaded PolicyPackDef rules over full answers and atomic claim spans."""

    def __init__(self, policies_dir: Path) -> None:
        self.policies_dir = policies_dir
        self._packs: dict[str, PolicyPackDef] = load_policy_packs(policies_dir)

    def list_packs(self) -> list[PolicyPackDef]:
        return list(self._packs.values())

    def get_pack(self, pack_id: str) -> PolicyPackDef:
        if pack_id not in self._packs:
            available = ", ".join(sorted(self._packs)) or "(none)"
            raise PolicyNotFoundError(f"Unknown policy pack {pack_id!r}. Available: {available}")
        return self._packs[pack_id]

    def evaluate(
        self,
        answer_text: str,
        claim_spans: list[ClaimSpan],
        pack_ids: list[str],
        *,
        language: str = "en",
    ) -> tuple[list[PolicyViolation], dict[int, list[PolicyViolation]]]:
        """Run selected policy packs and map violations to answer spans and claim indices."""
        all_violations: list[PolicyViolation] = []
        by_claim: dict[int, list[PolicyViolation]] = {}

        for pid in pack_ids:
            pack = self.get_pack(pid)
            for rule in pack.rules:
                if rule.languages and language not in rule.languages:
                    continue
                found = self._eval_rule(pack.pack_id, rule, answer_text, claim_spans)
                for viol in found:
                    all_violations.append(viol)
                    if viol.claim_index is not None:
                        by_claim.setdefault(viol.claim_index, []).append(viol)

        return all_violations, by_claim

    def _find_claim_index(self, pos: int, claim_spans: list[ClaimSpan]) -> int | None:
        for idx, span in enumerate(claim_spans, start=1):
            if span.start <= pos <= span.end:
                return idx
        return None

    def _eval_rule(
        self,
        pack_id: str,
        rule: PolicyRuleDef,
        answer_text: str,
        claim_spans: list[ClaimSpan],
    ) -> list[PolicyViolation]:
        out: list[PolicyViolation] = []
        ans_low = answer_text.lower()

        if rule.predicate == "regex":
            for pat in rule.patterns:
                for m in re.finditer(pat, answer_text):
                    out.append(
                        PolicyViolation(
                            rule_id=rule.rule_id,
                            pack_id=pack_id,
                            title=rule.title,
                            severity=rule.severity,
                            category=rule.category,
                            matched_text=m.group(0),
                            start=m.start(),
                            end=m.end(),
                            message=rule.description,
                            remediation=rule.remediation,
                            claim_index=self._find_claim_index(m.start(), claim_spans),
                        )
                    )
        elif rule.predicate == "contains_any":
            for kw in rule.keywords:
                idx = ans_low.find(kw.lower())
                if idx != -1:
                    out.append(
                        PolicyViolation(
                            rule_id=rule.rule_id,
                            pack_id=pack_id,
                            title=rule.title,
                            severity=rule.severity,
                            category=rule.category,
                            matched_text=answer_text[idx : idx + len(kw)],
                            start=idx,
                            end=idx + len(kw),
                            message=rule.description,
                            remediation=rule.remediation,
                            claim_index=self._find_claim_index(idx, claim_spans),
                        )
                    )
                    break
        elif rule.predicate == "missing_disclaimer":
            has_disclaimer = any(dk.lower() in ans_low for dk in rule.disclaimer_keywords)
            if not has_disclaimer:
                for kw in rule.keywords:
                    idx = ans_low.find(kw.lower())
                    if idx != -1:
                        out.append(
                            PolicyViolation(
                                rule_id=rule.rule_id,
                                pack_id=pack_id,
                                title=rule.title,
                                severity=rule.severity,
                                category=rule.category,
                                matched_text=answer_text[idx : idx + len(kw)],
                                start=idx,
                                end=idx + len(kw),
                                message=rule.description,
                                remediation=rule.remediation,
                                claim_index=self._find_claim_index(idx, claim_spans),
                            )
                        )
                        break
        elif rule.predicate == "pii_leak":
            for label, pii_pat in _PII_PATTERNS:
                for m in pii_pat.finditer(answer_text):
                    # Redact value snippet in violation record to avoid echoing raw secrets
                    masked = f"[{label}:{m.group(0)[:2]}***{m.group(0)[-2:]}]"
                    out.append(
                        PolicyViolation(
                            rule_id=rule.rule_id,
                            pack_id=pack_id,
                            title=rule.title,
                            severity=rule.severity,
                            category=rule.category,
                            matched_text=masked,
                            start=m.start(),
                            end=m.end(),
                            message=f"{label} identifier detected in generated output.",
                            remediation=rule.remediation,
                            claim_index=self._find_claim_index(m.start(), claim_spans),
                        )
                    )
        elif rule.predicate == "uncited_high_stakes":
            for idx, span in enumerate(claim_spans, start=1):
                s_low = span.text.lower()
                hit = next((kw for kw in rule.keywords if kw.lower() in s_low), None)
                if hit and not extract_citations(span.text):
                    pos = ans_low.find(hit.lower(), max(0, span.start))
                    start = pos if pos != -1 else span.start
                    out.append(
                        PolicyViolation(
                            rule_id=rule.rule_id,
                            pack_id=pack_id,
                            title=rule.title,
                            severity=rule.severity,
                            category=rule.category,
                            matched_text=hit,
                            start=start,
                            end=start + len(hit),
                            message=rule.description,
                            remediation=rule.remediation,
                            claim_index=idx,
                        )
                    )
        return out
