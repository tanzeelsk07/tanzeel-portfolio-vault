"""Deterministic seeded generator for realistic Indian UPI & multi-bank ledger datasets."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .models import BankSettlement, UpiTransaction

MERCHANTS: tuple[tuple[str, str, str, tuple[float, float]], ...] = (
    ("FreshMart Grocery", "freshmart@okaxis", "Groceries", (250.0, 2800.0)),
    ("BigBasket Daily", "bigbasket@ybl", "Groceries", (300.0, 3500.0)),
    ("Blinkit Express", "blinkit@paytm", "Groceries", (140.0, 1400.0)),
    ("Swiggy Foods", "swiggy@icici", "Dining", (180.0, 1250.0)),
    ("Zomato Dining", "zomato@hdfcbank", "Dining", (220.0, 1600.0)),
    ("Cafe Roast Koramangala", "caferoast@okhdfcbank", "Dining", (190.0, 950.0)),
    ("Metro Rail Pass", "dmrcmetro@sbi", "Transport", (100.0, 1200.0)),
    ("QuickCab Ride", "quickcab@okicici", "Transport", (95.0, 880.0)),
    ("IndiGo Airlines", "indigo@axisbank", "Transport", (2800.0, 9800.0)),
    ("FiberNet ISP", "fibernet@kotak", "Utilities", (599.0, 1999.0)),
    ("BESCOM Power", "bescom@sbi", "Utilities", (750.0, 4600.0)),
    ("Airtel Prepaid", "airtel@ybl", "Utilities", (299.0, 999.0)),
    ("Cloud Books India", "cloudbooks@paytm", "Education", (249.0, 2400.0)),
    ("Pixel Store", "pixelstore@icici", "Software", (399.0, 4500.0)),
    ("Apollo Pharmacy", "apollo@hdfcbank", "Healthcare", (120.0, 2600.0)),
    ("Croma Electronics", "croma@axisbank", "Shopping", (1200.0, 16500.0)),
)

UPI_APPS = ("phonepe", "gpay", "paytm")
BANKS = ("hdfc", "sbi", "icici", "axis", "kotak")


@dataclass
class GeneratedDataset:
    upi_rows: list[UpiTransaction]
    bank_rows: list[BankSettlement]
    ground_truth: dict[str, list[str]] = field(default_factory=dict)


def generate_dataset(
    *,
    num_transactions: int = 2000,
    seed: int = 42,
    start_date: datetime = datetime(2026, 7, 1, 8, 0, 0),
    anomaly_rate: float = 0.04,
) -> GeneratedDataset:
    """Generate paired UPI & bank ledgers with planted, labeled ground-truth anomalies."""
    rng = random.Random(seed)
    upi_rows: list[UpiTransaction] = []
    bank_rows: list[BankSettlement] = []
    gt: dict[str, list[str]] = {
        "PENDING_VS_SETTLED": [],
        "REVERSAL_STILL_DEBITED": [],
        "AMOUNT_MISMATCH": [],
        "MISSING_IN_BANK": [],
        "DUPLICATE_DEBIT": [],
        "ORPHAN_BANK_ENTRY": [],
        "NEGATIVE_AMOUNT": [],
    }

    base_rrn = 610000000000 + (seed % 999) * 1000000
    for i in range(1, num_transactions + 1):
        merchant, vpa, category, (lo, hi) = rng.choice(MERCHANTS)
        institution = rng.choice(UPI_APPS)
        bank_inst = rng.choice(BANKS)
        offset_min = rng.randint(0, 180 * 24 * 60)
        tx_dt = start_date + timedelta(minutes=offset_min)
        amount = round(rng.uniform(lo, hi), 2)
        ref_id = str(base_rrn + i)
        tx_id = f"UPI-{i:07d}"
        bank_id = f"BNK-{i:07d}"
        lag_hours = rng.uniform(0.05, 18.0)
        bank_dt = tx_dt + timedelta(hours=lag_hours)

        roll = rng.random()
        if roll < anomaly_rate:
            kind = rng.choice(
                (
                    "PENDING_VS_SETTLED",
                    "REVERSAL_STILL_DEBITED",
                    "AMOUNT_MISMATCH",
                    "MISSING_IN_BANK",
                    "DUPLICATE_DEBIT",
                    "NEGATIVE_AMOUNT",
                )
            )
            if kind == "PENDING_VS_SETTLED":
                upi_rows.append(UpiTransaction(tx_id, ref_id, tx_dt, merchant, category, "DEBIT", "COMPLETED", amount, vpa, institution, row_number=i))
                bank_rows.append(BankSettlement(bank_id, ref_id, bank_dt, "PENDING", amount, bank_inst, f"UPI/DR/{ref_id}/{merchant}", merchant, row_number=i))
                gt["PENDING_VS_SETTLED"].append(tx_id)
            elif kind == "REVERSAL_STILL_DEBITED":
                upi_rows.append(UpiTransaction(tx_id, ref_id, tx_dt, merchant, category, "DEBIT", "REVERSED", amount, vpa, institution, row_number=i))
                bank_rows.append(BankSettlement(bank_id, ref_id, bank_dt, "SETTLED", amount, bank_inst, f"UPI/DR/{ref_id}/{merchant}", merchant, row_number=i))
                gt["REVERSAL_STILL_DEBITED"].append(tx_id)
            elif kind == "AMOUNT_MISMATCH":
                delta = round(rng.uniform(2.50, 95.00), 2)
                upi_rows.append(UpiTransaction(tx_id, ref_id, tx_dt, merchant, category, "DEBIT", "COMPLETED", amount, vpa, institution, row_number=i))
                bank_rows.append(BankSettlement(bank_id, ref_id, bank_dt, "SETTLED", round(amount + delta, 2), bank_inst, f"UPI/DR/{ref_id}/{merchant}", merchant, row_number=i))
                gt["AMOUNT_MISMATCH"].append(tx_id)
            elif kind == "MISSING_IN_BANK":
                upi_rows.append(UpiTransaction(tx_id, ref_id, tx_dt, merchant, category, "DEBIT", "COMPLETED", amount, vpa, institution, row_number=i))
                gt["MISSING_IN_BANK"].append(tx_id)
            elif kind == "NEGATIVE_AMOUNT":
                neg_amt = -abs(amount)
                upi_rows.append(UpiTransaction(tx_id, ref_id, tx_dt, merchant, category, "DEBIT", "COMPLETED", neg_amt, vpa, institution, row_number=i))
                bank_rows.append(BankSettlement(bank_id, ref_id, bank_dt, "SETTLED", neg_amt, bank_inst, f"UPI/DR/{ref_id}/{merchant}", merchant, row_number=i))
                gt["NEGATIVE_AMOUNT"].append(tx_id)
            else:  # DUPLICATE_DEBIT
                dup_ref = str(base_rrn + 90000000 + i)
                dup_id = f"UPI-{i:07d}-D"
                dup_dt = tx_dt + timedelta(minutes=rng.randint(1, 20))
                upi_rows.append(UpiTransaction(tx_id, ref_id, tx_dt, merchant, category, "DEBIT", "COMPLETED", amount, vpa, institution, row_number=i))
                bank_rows.append(BankSettlement(bank_id, ref_id, bank_dt, "SETTLED", amount, bank_inst, f"UPI/DR/{ref_id}/{merchant}", merchant, row_number=i))
                upi_rows.append(UpiTransaction(dup_id, dup_ref, dup_dt, merchant, category, "DEBIT", "COMPLETED", amount, vpa, institution, row_number=i))
                bank_rows.append(BankSettlement(f"BNK-{i:07d}-D", dup_ref, dup_dt + timedelta(hours=1), "SETTLED", amount, bank_inst, f"UPI/DR/{dup_ref}/{merchant}", merchant, row_number=i))
                gt["DUPLICATE_DEBIT"].append(dup_id)
        else:
            upi_rows.append(UpiTransaction(tx_id, ref_id, tx_dt, merchant, category, "DEBIT", "COMPLETED", amount, vpa, institution, row_number=i))
            bank_rows.append(BankSettlement(bank_id, ref_id, bank_dt, "SETTLED", amount, bank_inst, f"UPI/DR/{ref_id}/{merchant}", merchant, row_number=i))

    # Add a small cohort of orphan bank entries
    orphan_count = max(2, int(num_transactions * anomaly_rate * 0.15))
    for j in range(1, orphan_count + 1):
        ref_id = str(base_rrn + 80000000 + j)
        bank_id = f"BNK-ORPH-{j:05d}"
        dt = start_date + timedelta(minutes=rng.randint(0, 180 * 24 * 60))
        amt = round(rng.uniform(50.0, 2200.0), 2)
        bank_rows.append(BankSettlement(bank_id, ref_id, dt, "SETTLED", amt, rng.choice(BANKS), f"NEFT/CR/{ref_id}/UNKNOWN", "", row_number=j))
        gt["ORPHAN_BANK_ENTRY"].append(bank_id)

    upi_rows.sort(key=lambda t: t.tx_date)
    return GeneratedDataset(upi_rows=upi_rows, bank_rows=bank_rows, ground_truth=gt)
