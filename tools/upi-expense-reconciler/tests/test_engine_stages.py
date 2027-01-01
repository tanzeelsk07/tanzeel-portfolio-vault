"""Tests for 6-stage matching engine, split payments, fuzzy matching, SLA, risk, and ground truth."""

from __future__ import annotations

from datetime import datetime, timedelta

from upi_reconciler.engine import (
    ReconciliationEngine,
    canonical_merchant,
    evaluate_against_ground_truth,
    levenshtein_ratio,
    merchant_similarity,
    score_anomaly,
    token_jaccard,
)
from upi_reconciler.generator import generate_dataset
from upi_reconciler.models import BankSettlement, UpiTransaction
from upi_reconciler.schemas import ReconciliationConfigSchema


def test_similarity_primitives() -> None:
    assert canonical_merchant("Swiggy India Pvt Ltd") == "swiggy"
    assert token_jaccard("FreshMart Grocery", "FreshMart Store") == 0.5
    assert levenshtein_ratio("Swiggy", "Swigy") > 0.75
    assert merchant_similarity("FreshMart Grocery", "FRESHMART", vpa="freshmart@okaxis") >= 0.85
    assert merchant_similarity("", "ABC") == 0.0
    assert levenshtein_ratio("", "") == 1.0


def test_split_payment_and_fuzzy_matching_and_sla() -> None:
    base = datetime(2026, 10, 10, 10, 0)
    upi = [
        # Split payment legs summing to 1000.00
        UpiTransaction("S1", "RS1", base, "Croma Electronics", "Shopping", "DEBIT", "COMPLETED", 400.0),
        UpiTransaction("S2", "RS2", base + timedelta(minutes=2), "Croma Electronics", "Shopping", "DEBIT", "COMPLETED", 600.0),
        # Fuzzy match (different ref ID, same amount, within window, similar merchant)
        UpiTransaction("F1", "RF1", base, "Swiggy Foods", "Dining", "DEBIT", "COMPLETED", 345.0, vpa="swiggy@icici"),
        # Refund paired to debit + unmatched chargeback
        UpiTransaction("D1", "RD1", base, "Cloud Books India", "Education", "DEBIT", "COMPLETED", 500.0),
        UpiTransaction("RFND1", "RRFND1", base + timedelta(hours=3), "Cloud Books India", "Education", "REFUND", "COMPLETED", 200.0),
        UpiTransaction("CB1", "RCB1", base + timedelta(hours=1), "Unknown Vendor", "General", "CHARGEBACK", "COMPLETED", 150.0),
        # SLA breach (>48h lag)
        UpiTransaction("SLA1", "RSLA1", base, "FiberNet ISP", "Utilities", "DEBIT", "COMPLETED", 999.0),
    ]
    bank = [
        BankSettlement("BS1", "SPLIT-BNK", base + timedelta(minutes=10), "SETTLED", 1000.0),
        BankSettlement("BF1", "FUZZY-DIFF", base + timedelta(minutes=30), "SETTLED", 345.0, merchant_hint="SWIGGY"),
        BankSettlement("BD1", "RD1", base + timedelta(minutes=20), "SETTLED", 500.0),
        BankSettlement("BSLA1", "RSLA1", base + timedelta(hours=72), "SETTLED", 999.0),
    ]
    cfg = ReconciliationConfigSchema(
        enable_split_matching=True,
        enable_fuzzy_matching=True,
        duplicate_window_minutes=1,
        settlement_sla_hours=48.0,
    )
    rep = ReconciliationEngine(cfg).run(upi, bank, batch_label="advanced-test")
    assert rep.summary["split_matches"] == 1
    assert rep.summary["fuzzy_matches"] == 1
    assert rep.summary["refund_pairs"] == 1
    assert rep.summary["sla_breach_count"] == 1
    codes = {f.code for f in rep.findings}
    assert "CHARGEBACK_UNMATCHED" in codes
    assert "SLA_BREACH" in codes


def test_risk_score_escalation_and_ground_truth_eval() -> None:
    low = score_anomaly("ROUNDING_DIFF", amount=10.0)
    high = score_anomaly("PENDING_VS_SETTLED", amount=15000.0, amount_delta=600.0, lag_hours=60.0)
    assert low.score < high.score <= 100
    assert "EXCEEDS_HIGH_VALUE_LIMIT" in high.reason_codes
    assert "EXCEEDS_SETTLEMENT_SLA" in high.reason_codes

    ds = generate_dataset(num_transactions=600, seed=99, anomaly_rate=0.05)
    rep = ReconciliationEngine(ReconciliationConfigSchema(enable_split_matching=False, enable_fuzzy_matching=False)).run(ds.upi_rows, ds.bank_rows)
    ev = evaluate_against_ground_truth(rep, ds.ground_truth)
    assert ev["precision"] >= 0.90
    assert ev["recall"] >= 0.95
    assert ev["f1"] >= 0.92
