import unittest

from json_healer.cli import heal_payload


class TestEnterpriseHealer(unittest.TestCase):
    def test_unclosed_fence_trailing_comma_and_python_literals(self):
        raw = "```json\n// broken\n{tool: 'scan', ok: True, count: 3, missing: None,"
        sch = {"type": "object", "required": ["tool", "ok", "count"], "additionalProperties": True, "properties": {"count": {"type": "integer", "minimum": 1}}}
        res = heal_payload(raw, sch)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["parsed"]["count"], 3)
        self.assertIn("@@", res["diff"])

    def test_additional_properties_and_unique_items(self):
        sch = {"type": "object", "additionalProperties": False, "properties": {"tags": {"type": "array", "uniqueItems": True, "minItems": 1}}}
        res = heal_payload('{"tags":["a","a"],"extra":1}', sch)
        self.assertFalse(res["ok"])
        self.assertEqual(len(res["schema_errors"]), 2)

    def test_anyof_and_minlength(self):
        sch = {"anyOf": [{"type": "string", "minLength": 4}, {"type": "integer", "minimum": 10}]}
        self.assertTrue(heal_payload('"epic"', sch)["ok"])
        self.assertTrue(heal_payload('42', sch)["ok"])
        self.assertFalse(heal_payload('"hi"', sch)["ok"])
