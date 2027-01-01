import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from upi_reconciler.cli import main as cli_main
from upi_reconciler.parser import load_bank_csv, load_upi_csv
from upi_reconciler.reporters import to_html, to_json, to_markdown
from upi_reconciler.rules import reconcile
from upi_reconciler.store import save_to_sqlite

DATA = Path(__file__).resolve().parent.parent / "data"


class TestEnterpriseReconciler(unittest.TestCase):
    def setUp(self):
        self.upi = load_upi_csv(DATA / "sample_upi.csv")
        self.bank = load_bank_csv(DATA / "sample_bank.csv")
        self.rep = reconcile(self.upi, self.bank)

    def test_all_seven_core_rules_fire(self):
        codes = {f.code for f in self.rep.findings}
        for exp in ("DUPLICATE_DEBIT", "PENDING_VS_SETTLED", "REVERSAL_STILL_DEBITED", "ROUNDING_DIFF", "AMOUNT_MISMATCH", "MISSING_IN_BANK", "ORPHAN_BANK_ENTRY"):
            self.assertIn(exp, codes)

    def test_sqlite_views_created(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "ledger.sqlite"
            save_to_sqlite(db, self.upi, self.bank, self.rep)
            conn = sqlite3.connect(str(db))
            anomalies = conn.execute("SELECT SUM(total) FROM v_open_anomalies").fetchone()[0]
            months = conn.execute("SELECT COUNT(*) FROM v_monthly_net").fetchone()[0]
            conn.close()
            self.assertEqual(anomalies, len(self.rep.findings))
            self.assertGreaterEqual(months, 2)

    def test_cli_json_and_fail_gate(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "rep.json"
            rc = cli_main(["--upi", str(DATA / "sample_upi.csv"), "--bank", str(DATA / "sample_bank.csv"), "--format", "json", "--out", str(out), "--fail-on-critical"])
            self.assertEqual(rc, 2)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["clean_matches"], 5)

    def test_html_and_markdown_reporters(self):
        self.assertIn("<h1>UPI Reconciliation Report</h1>", to_html(self.rep))
        self.assertIn("PENDING_VS_SETTLED", to_markdown(self.rep))
        self.assertEqual(json.loads(to_json(self.rep))["summary"]["upi_rows"], 10)
