import unittest

from rag_auditor.engine import audit_document, cosine


class TestEnterpriseRag(unittest.TestCase):
    def test_refund_policy_multi_verdict(self):
        src = "Clause 4.2: Refunds are reviewed after return inspection. No fixed payout deadline is stated for disputes pending bank reconciliation."
        ans = "Refunds are reviewed after return inspection. Guaranteed payout in 24 hours. Always instant credit. Pending bank reconciliation means no fixed deadline."
        rep = audit_document(src, ans)
        vs = [c["verdict"] for c in rep["claims"]]
        self.assertEqual(vs, ["SUPPORTED", "NUMERIC_MISMATCH", "EXCEPTION_MISSING", "SUPPORTED"])
        self.assertEqual(rep["summary"]["grounded_pct"], 50.0)

    def test_cosine_similarity_bounds(self):
        self.assertAlmostEqual(cosine(["ue5", "gas"], ["ue5", "gas"]), 1.0, places=4)
        self.assertEqual(cosine(["foo"], ["bar"]), 0.0)
