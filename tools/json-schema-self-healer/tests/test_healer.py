import unittest

from healer import heal_and_validate


class TestJsonHealer(unittest.TestCase):
    def test_repairs_fenced_pythonic_json(self):
        broken = """```json
        // model output
        {
          tool: 'flag_ue5_defect',
          severity: 'CRITICAL',
          line: 42,
          verified: True,
          notes: None,
        }
        ```"""
        schema = {
            "type": "object",
            "required": ["tool", "severity", "line", "verified"],
            "properties": {
                "tool": {"type": "string"},
                "severity": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
                "line": {"type": "integer", "minimum": 1},
                "verified": {"type": "boolean"},
            },
        }
        res = heal_and_validate(broken, schema)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["parsed"]["line"], 42)
        self.assertTrue(len(res["repairs"]) >= 4)

    def test_flags_schema_violations(self):
        bad = '{"severity":"INVALID","line":0}'
        schema = {
            "type": "object",
            "required": ["tool", "severity", "line"],
            "properties": {
                "tool": {"type": "string"},
                "severity": {"type": "string", "enum": ["CRITICAL", "HIGH"]},
                "line": {"type": "integer", "minimum": 1},
            },
        }
        res = heal_and_validate(bad, schema)
        self.assertFalse(res["ok"])
        self.assertEqual(len(res["schema_errors"]), 3)

    def test_repairs_unclosed_fence_and_brace(self):
        broken = "```json\n// unclosed output\n{\n  tool: 'flag_ue5_defect',\n  line: 10,\n"
        res = heal_and_validate(broken, {"type": "object", "required": ["tool", "line"]})
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["parsed"], {"tool": "flag_ue5_defect", "line": 10})


if __name__ == "__main__":
    unittest.main()
