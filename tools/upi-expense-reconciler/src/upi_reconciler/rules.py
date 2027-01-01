from __future__ import annotations
from collections import Counter, defaultdict
from datetime import datetime
from typing import Dict, List, Tuple
from .models import BankSettlement, Finding, ReconciliationReport, UpiTransaction

SETTLED_STATES = {"COMPLETED", "SETTLED", "SUCCESS"}
PENDING_STATES = {"PENDING", "PROCESSING", "HOLD"}


def reconcile(
    upi_rows: List[UpiTransaction],
    bank_rows: List[BankSettlement],
    duplicate_window_minutes: int = 30,
    rounding_tolerance: float = 0.05,
    high_value_threshold: float = 10000.0,
) -> ReconciliationReport:
    bank_by_ref: Dict[str, BankSettlement] = {b.ref_id: b for b in bank_rows if b.ref_id}
    findings: List[Finding] = []
    recent: List[Tuple[str, float, datetime, str]] = []
    monthly: Dict[str, float] = defaultdict(float)
    cats: Dict[str, float] = defaultdict(float)
    seen_refs = set()
    gross = 0.0
    refunds = 0.0
    clean = 0

    for tx in upi_rows:
        if tx.amount < 0:
            findings.append(Finding("NEGATIVE_AMOUNT", "HIGH", tx.tx_id, tx.ref_id, f"Negative amount ₹{tx.amount:.2f} requires manual review."))
        if tx.amount >= high_value_threshold:
            findings.append(Finding("HIGH_VALUE_ALERT", "LOW", tx.tx_id, tx.ref_id, f"Transaction ₹{tx.amount:.2f} exceeds ₹{high_value_threshold:.2f} review threshold."))

        if tx.status in SETTLED_STATES:
            if tx.tx_type == "REFUND":
                refunds = round(refunds + tx.amount, 2)
                monthly[tx.month] = round(monthly[tx.month] - tx.amount, 2)
                cats[tx.category] = round(cats[tx.category] - tx.amount, 2)
            else:
                gross = round(gross + tx.amount, 2)
                monthly[tx.month] = round(monthly[tx.month] + tx.amount, 2)
                cats[tx.category] = round(cats[tx.category] + tx.amount, 2)

        if tx.tx_type == "DEBIT" and tx.status not in {"FAILED", "REVERSED"}:
            for pm, pa, pdt, pid in recent:
                delta_min = abs((tx.tx_date - pdt).total_seconds()) / 60.0
                if pm.lower() == tx.merchant.lower() and abs(pa - tx.amount) < 0.005 and delta_min <= duplicate_window_minutes:
                    findings.append(Finding("DUPLICATE_DEBIT", "HIGH", tx.tx_id, tx.ref_id, f"Matches {pid} ({tx.merchant}, ₹{tx.amount:.2f}) within {delta_min:.0f} min."))
                    break
            recent.append((tx.merchant, tx.amount, tx.tx_date, tx.tx_id))

        bank = bank_by_ref.get(tx.ref_id)
        if bank:
            seen_refs.add(tx.ref_id)
            diff = round(abs(tx.amount - bank.amount), 2)
            if tx.status in SETTLED_STATES and bank.status in PENDING_STATES:
                findings.append(Finding("PENDING_VS_SETTLED", "CRITICAL", tx.tx_id, tx.ref_id, f"App reports {tx.status}, bank remains {bank.status}."))
            elif tx.status == "REVERSED" and bank.status in SETTLED_STATES:
                findings.append(Finding("REVERSAL_STILL_DEBITED", "HIGH", tx.tx_id, tx.ref_id, f"App REVERSED while bank settled ₹{bank.amount:.2f}."))
            elif diff > rounding_tolerance:
                findings.append(Finding("AMOUNT_MISMATCH", "MEDIUM", tx.tx_id, tx.ref_id, f"UPI ₹{tx.amount:.2f} vs Bank ₹{bank.amount:.2f} (Δ ₹{diff:.2f})."))
            elif diff > 0:
                findings.append(Finding("ROUNDING_DIFF", "LOW", tx.tx_id, tx.ref_id, f"Rounding delta ₹{diff:.2f} within tolerance ₹{rounding_tolerance:.2f}."))
            else:
                clean += 1
        elif tx.ref_id and tx.status in SETTLED_STATES:
            findings.append(Finding("MISSING_IN_BANK", "HIGH", tx.tx_id, tx.ref_id, f"No bank settlement found for ref_id {tx.ref_id} (₹{tx.amount:.2f})."))

    for ref, bank in bank_by_ref.items():
        if ref not in seen_refs:
            findings.append(Finding("ORPHAN_BANK_ENTRY", "MEDIUM", bank.bank_id, ref, f"Bank ref_id {ref} (₹{bank.amount:.2f}) absent from UPI ledger."))

    counts = dict(Counter(f.code for f in findings))
    return ReconciliationReport(
        summary={
            "upi_rows": len(upi_rows),
            "bank_rows": len(bank_rows),
            "clean_matches": clean,
            "findings_count": len(findings),
            "gross_spend": gross,
            "total_refunds": refunds,
            "net_spend": round(gross - refunds, 2),
        },
        monthly_totals=dict(sorted(monthly.items())),
        category_totals=dict(sorted(cats.items(), key=lambda kv: kv[1], reverse=True)),
        anomaly_counts=counts,
        findings=findings,
    )
