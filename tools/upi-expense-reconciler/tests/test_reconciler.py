import sqlite3
import tempfile
import unittest
from pathlib import Path

from reconciler import format_csv, format_markdown, load_csv_rows, persist_sqlite, reconcile_records

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class TestReconciler(unittest.TestCase):
    def setUp(self):
        self.upi = load_csv_rows(DATA_DIR / "sample_upi.csv")
        self.bank = load_csv_rows(DATA_DIR / "sample_bank.csv")
        self.report = reconcile_records(self.upi, self.bank)

    def test_detects_all_mismatch_classes(self):
        codes = {f["code"] for f in self.report["findings"]}
        self.assertIn("DUPLICATE_DEBIT", codes)
        self.assertIn("PENDING_VS_SETTLED", codes)
        self.assertIn("REVERSAL_STILL_DEBITED", codes)
        self.assertIn("ROUNDING_DIFF", codes)
        self.assertIn("AMOUNT_MISMATCH", codes)
        self.assertIn("MISSING_IN_BANK", codes)
        self.assertIn("ORPHAN_BANK_ENTRY", codes)

    def test_summary_totals(self):
        s = self.report["summary"]
        self.assertEqual(s["upi_rows"], 10)
        self.assertEqual(s["bank_rows"], 10)
        self.assertEqual(s["clean_matches"], 5)
        self.assertEqual(s["total_refunds"], 300.0)
        self.assertAlmostEqual(s["net_spend"], s["gross_spend"] - s["total_refunds"], places=2)

    def test_sqlite_persistence_and_exports(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "test.sqlite"
            persist_sqlite(db, self.upi, self.bank, self.report)
            conn = sqlite3.connect(str(db))
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM upi_tx").fetchone()[0], 10)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM findings").fetchone()[0], len(self.report["findings"]))
            conn.close()
        self.assertIn("# UPI & Bank Settlement Reconciliation Report", format_markdown(self.report))
        self.assertIn("DUPLICATE_DEBIT", format_csv(self.report))


if __name__ == "__main__":
    unittest.main()
