"""Tests for Draft 2020-12 validator, $ref resolver, and policy-aware schema healer."""

from __future__ import annotations

import pytest

from json_healer.compat import heal_and_validate, repair_json_text, validate_schema
from json_healer.exceptions import SchemaResolutionError
from json_healer.pipeline import heal_document
from json_healer.schema_healer import dereference, heal_against_schema, resolve_ref, validate
from json_healer.schemas import HealingPolicy


class TestSchemaValidatorAndHealer:
    def test_ref_resolution_and_cycle_guard(self) -> None:
        root = {
            "$defs": {
                "CycleA": {"$ref": "#/$defs/CycleB"},
                "CycleB": {"$ref": "#/$defs/CycleA"},
                "Item": {"type": "string", "minLength": 2},
                "Alias": {"$ref": "#/$defs/Item"},
                "Scalar": "not-an-object",
            }
        }
        assert resolve_ref("#", root) is root
        assert resolve_ref("#/$defs/Item", root) == {"type": "string", "minLength": 2}
        assert dereference({"$ref": "#/$defs/Alias"}, root) == {"type": "string", "minLength": 2}
        with pytest.raises(SchemaResolutionError):
            resolve_ref("#/$defs/Missing", root)
        with pytest.raises(SchemaResolutionError):
            resolve_ref("#/$defs/Scalar", root)
        with pytest.raises(SchemaResolutionError):
            resolve_ref("https://example.com/external.json", root)
        with pytest.raises(SchemaResolutionError):
            dereference({"$ref": "#/$defs/CycleA"}, root)

    def test_draft_2020_12_keywords(self) -> None:
        schema = {
            "type": "object",
            "required": ["kind", "score", "email", "site", "code"],
            "allOf": [{"properties": {"score": {"minimum": 0}}}],
            "not": {"properties": {"kind": {"const": "banned"}}},
            "if": {"properties": {"kind": {"const": "pro"}}},
            "then": {"required": ["license"]},
            "else": {"properties": {"score": {"maximum": 50}}},
            "oneOf": [
                {"properties": {"score": {"multipleOf": 5}}},
                {"properties": {"kind": {"const": "override"}}},
            ],
            "properties": {
                "kind": {"type": "string"},
                "score": {"type": "integer", "exclusiveMaximum": 100},
                "email": {"type": "string", "format": "email"},
                "site": {"type": "string", "format": "uri"},
                "code": {"type": "string", "pattern": "^[A-Z]{2}-\\d+$"},
                "license": {"type": "string", "minLength": 4},
            },
        }
        ok_doc = {
            "kind": "pro",
            "score": 25,
            "email": "dev@example.org",
            "site": "https://example.org/docs",
            "code": "AB-12",
            "license": "MIT-1",
        }
        assert validate(ok_doc, schema) == []

        bad_doc = {
            "kind": "banned",
            "score": 100,
            "email": "not-an-email",
            "site": "ftp-missing-scheme",
            "code": "bad",
        }
        errs = validate(bad_doc, schema)
        assert len(errs) >= 5

        else_fail = {
            "kind": "basic",
            "score": 60,
            "email": "a@b.co",
            "site": "http://b.co",
            "code": "XY-1",
        }
        assert any("maximum" in e for e in validate(else_fail, schema))

    def test_string_array_object_constraints_and_uuid_date(self) -> None:
        schema = {
            "type": "object",
            "minProperties": 2,
            "maxProperties": 4,
            "properties": {
                "id": {"type": "string", "format": "uuid"},
                "day": {"type": "string", "format": "date"},
                "ts": {"type": "string", "format": "date-time"},
                "tags": {"type": "array", "minItems": 1, "maxItems": 3, "uniqueItems": True, "items": {"type": "string"}},
            },
        }
        good = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "day": "2026-10-15",
            "ts": "2026-10-15T09:30:00Z",
            "tags": ["a", "b"],
        }
        assert validate_schema(good, schema) == []
        bad = {"id": "nope", "day": "bad-date", "ts": "bad-ts", "tags": ["a", "a", "b", "c"], "extra": 1}
        errs = validate_schema(bad, schema)
        assert len(errs) >= 5

    def test_permissive_healing_coercion_fuzzy_enum_typos_defaults(self) -> None:
        schema = {
            "type": "object",
            "required": ["tool", "severity", "line", "verified", "tags"],
            "additionalProperties": False,
            "properties": {
                "tool": {"type": "string", "default": "static_check"},
                "severity": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
                "line": {"type": "integer", "minimum": 1},
                "verified": {"type": "boolean"},
                "ratio": {"type": "number"},
                "label": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
            },
        }
        raw = '{"sevrity": "critcal", "line": "42", "verified": "yes", "ratio": "0.75", "label": 99, "tags": "gc", "junk": 1}'
        strict = heal_document(raw, schema, policy=HealingPolicy.STRICT)
        assert not strict.ok
        assert strict.status == "schema_invalid"

        perm = heal_document(raw, schema, policy=HealingPolicy.PERMISSIVE)
        assert perm.ok, perm
        assert perm.parsed == {
            "tool": "static_check",
            "severity": "CRITICAL",
            "line": 42,
            "verified": True,
            "ratio": 0.75,
            "label": "99",
            "tags": ["gc"],
        }
        assert "junk" not in perm.parsed
        assert len(perm.trace) >= 5
        assert len(perm.patch) >= 4

    def test_permissive_boolean_and_float_coercion_and_dedupe(self) -> None:
        schema = {
            "type": "object",
            "properties": {
                "flag_off": {"type": "boolean"},
                "flag_int": {"type": "boolean"},
                "count": {"type": "integer"},
                "tags": {"type": "array", "uniqueItems": True, "items": {"type": "string"}},
                "choice": {"anyOf": [{"type": "integer"}, {"type": "string", "minLength": 5}]},
            },
        }
        val, steps = heal_against_schema(
            {"flag_off": "no", "flag_int": 1, "count": 5.0, "tags": ["x", "x", "y"], "choice": "12"},
            schema,
            policy=HealingPolicy.PERMISSIVE,
        )
        assert val["flag_off"] is False
        assert val["flag_int"] is True
        assert val["count"] == 5
        assert val["tags"] == ["x", "y"]
        assert val["choice"] == 12
        assert len(steps) >= 4

    def test_compat_helpers_round_trip(self) -> None:
        repaired, steps = repair_json_text("{a: True,}")
        assert '"a": true' in repaired
        assert len(steps) >= 1

        unrec_text, _ = repair_json_text("just plain prose no braces")
        assert unrec_text == "just plain prose no braces"

        legacy = heal_and_validate("just plain prose no braces")
        assert legacy["ok"] is False
        assert legacy["status"] == "unrecoverable"
        assert legacy["parsed"] is None

        legacy_ok = heal_and_validate("```json\n{a: 1,}\n```")
        assert legacy_ok["ok"] is True
        assert legacy_ok["parsed"] == {"a": 1}
