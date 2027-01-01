import unittest

from auditor import audit_answer


class TestRagAuditor(unittest.TestCase):
    def test_detects_numeric_and_exception_issues(self):
        src = (
            "Clause 4.2: Refunds are reviewed after return inspection. "
            "No fixed payout deadline is stated for flagged disputes pending bank reconciliation."
        )
        ans = (
            "Refunds are reviewed after return inspection. "
            "Your payout is guaranteed within 24 hours. "
            "Always instant credit with zero delay. "
            "Flagged disputes depend on pending bank reconciliation with no fixed deadline."
        )
        rep = audit_answer(src, ans)
        verdicts = [c["verdict"] for c in rep["claims"]]
        self.assertEqual(verdicts[0], "SUPPORTED")
        self.assertEqual(verdicts[1], "NUMERIC_MISMATCH")
        self.assertEqual(verdicts[2], "EXCEPTION_MISSING")
        self.assertEqual(verdicts[3], "SUPPORTED")
        self.assertEqual(rep["summary"]["flagged"], 2)


if __name__ == "__main__":
    unittest.main()
