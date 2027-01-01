"""Tests for YAML/JSON Policy DSL loading, validation, PII masking, and all predicates."""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_auditor.exceptions import PolicyNotFoundError, PolicyValidationError
from rag_auditor.multilingual import split_claims
from rag_auditor.policies import PolicyEngine, load_policy_packs, validate_policy_pack_dict
from rag_auditor.schemas import SeverityTier


class TestPolicyDsl:
    def test_builtin_packs_loaded_and_error_on_unknown(self, policy_engine: PolicyEngine) -> None:
        ids = {p.pack_id for p in policy_engine.list_packs()}
        assert {"indian_consumer_rights", "commercial_saas_legal", "enterprise_ai_grounding"} == ids
        assert len(policy_engine.get_pack("indian_consumer_rights").rules) == 7
        with pytest.raises(PolicyNotFoundError):
            policy_engine.get_pack("missing_pack")

    def test_consumer_dark_patterns_and_saas_pii_masking(self, policy_engine: PolicyEngine) -> None:
        ans = (
            "Only 3 left in stock! Extra convenience fee added at final step. "
            "Buyer accepts unlimited liability and PAN ABCDE1234F leaked here."
        )
        spans = split_claims(ans)
        viols, by_claim = policy_engine.evaluate(
            ans, spans, ["indian_consumer_rights", "commercial_saas_legal"]
        )
        rule_ids = {v.rule_id for v in viols}
        assert {"IN_CR_001", "IN_CR_002", "LEGAL_SAAS_001", "LEGAL_SAAS_004"}.issubset(rule_ids)
        pii = next(v for v in viols if v.rule_id == "LEGAL_SAAS_004")
        assert "ABCDE1234F" not in pii.matched_text  # Raw secret must be masked
        assert "PAN" in pii.matched_text
        assert by_claim

    def test_contains_any_missing_disclaimer_and_uncited_high_stakes(self, tmp_path: Path) -> None:
        json_pack = tmp_path / "custom.json"
        json_pack.write_text(
            '{"pack_id":"custom_test","name":"Custom","description":"Test",'
            '"rules":['
            '{"rule_id":"C1","title":"kw","severity":"WARN","category":"kw","description":"d","predicate":"contains_any","keywords":["forbidden phrase"]},'
            '{"rule_id":"C2","title":"disc","severity":"INFO","category":"d","description":"d","predicate":"missing_disclaimer","keywords":["tax advice"],"disclaimer_keywords":["not legal advice"]},'
            '{"rule_id":"C3","title":"cite","severity":"INFO","category":"c","description":"d","predicate":"uncited_high_stakes","keywords":["statutorily required"],"require_citation":true}'
            ']}',
            encoding="utf-8",
        )
        packs = load_policy_packs(tmp_path)
        assert "custom_test" in packs
        eng = PolicyEngine(tmp_path)
        text = "This contains a forbidden phrase and gives tax advice that is statutorily required."
        viols, _ = eng.evaluate(text, split_claims(text), ["custom_test"])
        assert {v.rule_id for v in viols} == {"C1", "C2", "C3"}
        assert any(v.severity == SeverityTier.WARN for v in viols)

    def test_invalid_policy_schemas_and_regex_rejected(self, tmp_path: Path) -> None:
        with pytest.raises(PolicyValidationError):
            validate_policy_pack_dict({"pack_id": "bad"})
        with pytest.raises(PolicyValidationError):
            validate_policy_pack_dict(
                {
                    "pack_id": "bad_re",
                    "name": "Bad",
                    "description": "d",
                    "rules": [
                        {
                            "rule_id": "R1",
                            "title": "t",
                            "severity": "BLOCK",
                            "category": "c",
                            "description": "d",
                            "predicate": "regex",
                            "patterns": ["[unclosed"],
                        }
                    ],
                }
            )
        bad_yaml = tmp_path / "list.yaml"
        bad_yaml.write_text("- item1\n- item2\n", encoding="utf-8")
        with pytest.raises(PolicyValidationError):
            load_policy_packs(tmp_path)
        assert load_policy_packs(tmp_path / "nonexistent") == {}
