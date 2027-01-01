"""Six-stage deterministic Indian UPI & multi-bank reconciliation engine."""

from __future__ import annotations

import hashlib
import math
import time
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

from ..models import BankSettlement, Finding, MatchLink, ReconciliationReport, UpiTransaction
from ..schemas import ReconciliationConfigSchema
from .risk import score_anomaly
from .similarity import merchant_similarity

SETTLED_STATES = frozenset({"COMPLETED", "SETTLED", "SUCCESS"})
PENDING_STATES = frozenset({"PENDING", "PROCESSING", "HOLD"})
REVERSED_STATES = frozenset({"REVERSED", "REFUNDED", "CHARGEBACK"})


def _compute_batch_id(upi_rows: list[UpiTransaction], bank_rows: list[BankSettlement]) -> str:
    h = hashlib.sha256()
    for tx in upi_rows[:250]:
        h.update(f"U|{tx.tx_id}|{tx.ref_id}|{tx.amount:.2f}|{tx.status}\n".encode())
    for bk in bank_rows[:250]:
        h.update(f"B|{bk.bank_id}|{bk.ref_id}|{bk.amount:.2f}|{bk.status}\n".encode())
    h.update(f"COUNTS|{len(upi_rows)}|{len(bank_rows)}".encode())
    return f"batch-{h.hexdigest()[:12]}"


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    rank = (pct / 100.0) * (len(s) - 1)
    lo = int(math.floor(rank))
    hi = min(len(s) - 1, lo + 1)
    return s[lo] + (s[hi] - s[lo]) * (rank - lo)


class ReconciliationEngine:
    """Executes exact, split, refund/chargeback, fuzzy, duplicate, and SLA reconciliation stages."""

    def __init__(self, config: ReconciliationConfigSchema | None = None) -> None:
        self.config = config or ReconciliationConfigSchema()

    def _make_finding(
        self,
        *,
        idx: int,
        code: str,
        severity: str,
        stage: str,
        tx_id: str,
        ref_id: str,
        detail: str,
        amount: float = 0.0,
        amount_delta: float = 0.0,
        lag_hours: float = 0.0,
        matched_ids: tuple[str, ...] = (),
    ) -> Finding:
        risk = score_anomaly(
            code,
            amount=amount,
            amount_delta=amount_delta,
            lag_hours=lag_hours,
            high_value_threshold=self.config.high_value_threshold_inr,
            sla_hours=self.config.settlement_sla_hours,
        )
        return Finding(
            finding_id=f"FND-{idx:05d}",
            code=code,
            severity=severity,
            stage=stage,
            tx_id=tx_id,
            ref_id=ref_id,
            detail=detail,
            risk_score=risk.score,
            reason_codes=risk.reason_codes,
            recommended_action=risk.recommended_action,
            amount_delta=round(amount_delta, 2),
            matched_ids=matched_ids,
        )

    def run(
        self,
        upi_rows: list[UpiTransaction],
        bank_rows: list[BankSettlement],
        *,
        batch_label: str = "",
        quarantined_upi: int = 0,
        quarantined_bank: int = 0,
    ) -> ReconciliationReport:
        t0 = time.perf_counter()
        cfg = self.config
        findings: list[Finding] = []
        match_links: list[MatchLink] = []
        stage_counts: Counter[str] = Counter()
        finding_seq = 0

        def emit(
            code: str,
            severity: str,
            stage: str,
            tx_id: str,
            ref_id: str,
            detail: str,
            *,
            amount: float = 0.0,
            amount_delta: float = 0.0,
            lag_hours: float = 0.0,
            matched_ids: tuple[str, ...] = (),
        ) -> None:
            nonlocal finding_seq
            finding_seq += 1
            stage_counts[stage] += 1
            findings.append(
                self._make_finding(
                    idx=finding_seq,
                    code=code,
                    severity=severity,
                    stage=stage,
                    tx_id=tx_id,
                    ref_id=ref_id,
                    detail=detail,
                    amount=amount,
                    amount_delta=amount_delta,
                    lag_hours=lag_hours,
                    matched_ids=matched_ids,
                )
            )

        # Index bank rows by reference ID (preserving duplicates if any)
        bank_by_ref: dict[str, BankSettlement] = {b.ref_id: b for b in bank_rows if b.ref_id}
        matched_upi: set[str] = set()
        matched_bank_ids: set[str] = set()
        seen_refs: set[str] = set()
        lag_hours_samples: list[float] = []

        monthly: dict[str, float] = defaultdict(float)
        cats: dict[str, float] = defaultdict(float)
        gross = 0.0
        refunds = 0.0
        clean = 0
        fuzzy_matches = 0
        split_matches = 0
        refund_pairs = 0
        sla_breaches = 0

        # Stage 0 & 5: Transaction hygiene, totals, and duplicate debit velocity bucketed by (merchant, rounded amount)
        velocity_buckets: dict[tuple[str, int], list[tuple[datetime, str]]] = defaultdict(list)

        for tx in upi_rows:
            if tx.amount < 0:
                emit(
                    "NEGATIVE_AMOUNT",
                    "HIGH",
                    "hygiene",
                    tx.tx_id,
                    tx.ref_id,
                    f"Negative amount ₹{tx.amount:.2f} requires manual review.",
                    amount=abs(tx.amount),
                )
            if tx.amount >= cfg.high_value_threshold_inr:
                emit(
                    "HIGH_VALUE_ALERT",
                    "LOW",
                    "hygiene",
                    tx.tx_id,
                    tx.ref_id,
                    f"Transaction ₹{tx.amount:.2f} exceeds ₹{cfg.high_value_threshold_inr:.2f} review threshold.",
                    amount=tx.amount,
                )

            if tx.status in SETTLED_STATES:
                if tx.tx_type in {"REFUND", "CHARGEBACK", "REVERSAL"}:
                    refunds = round(refunds + tx.amount, 2)
                    monthly[tx.month] = round(monthly[tx.month] - tx.amount, 2)
                    cats[tx.category] = round(cats[tx.category] - tx.amount, 2)
                else:
                    gross = round(gross + tx.amount, 2)
                    monthly[tx.month] = round(monthly[tx.month] + tx.amount, 2)
                    cats[tx.category] = round(cats[tx.category] + tx.amount, 2)

            if tx.tx_type == "DEBIT" and tx.status not in {"FAILED", "REVERSED"}:
                key = (tx.merchant.lower(), round(tx.amount * 100))
                bucket = velocity_buckets[key]
                for pdt, pid in bucket:
                    delta_min = abs((tx.tx_date - pdt).total_seconds()) / 60.0
                    if delta_min <= cfg.duplicate_window_minutes:
                        emit(
                            "DUPLICATE_DEBIT",
                            "HIGH",
                            "duplicate_velocity",
                            tx.tx_id,
                            tx.ref_id,
                            f"Matches {pid} ({tx.merchant}, ₹{tx.amount:.2f}) within {delta_min:.0f} min.",
                            amount=tx.amount,
                            matched_ids=(pid,),
                        )
                        break
                bucket.append((tx.tx_date, tx.tx_id))

        # Stage 1: Exact UTR / RRN matching
        unmatched_upi: list[UpiTransaction] = []
        for tx in upi_rows:
            bank = bank_by_ref.get(tx.ref_id)
            if bank is None:
                unmatched_upi.append(tx)
                continue
            seen_refs.add(tx.ref_id)
            matched_upi.add(tx.tx_id)
            matched_bank_ids.add(bank.bank_id)
            lag_h = max(0.0, (bank.tx_date - tx.tx_date).total_seconds() / 3600.0)
            if bank.status in SETTLED_STATES:
                lag_hours_samples.append(lag_h)
            diff = round(abs(tx.amount - bank.amount), 2)

            if tx.status in SETTLED_STATES and bank.status in PENDING_STATES:
                emit(
                    "PENDING_VS_SETTLED",
                    "CRITICAL",
                    "exact_utr",
                    tx.tx_id,
                    tx.ref_id,
                    f"App reports {tx.status}, bank remains {bank.status}.",
                    amount=tx.amount,
                    lag_hours=lag_h,
                    matched_ids=(bank.bank_id,),
                )
            elif tx.status in REVERSED_STATES and bank.status in SETTLED_STATES:
                emit(
                    "REVERSAL_STILL_DEBITED",
                    "HIGH",
                    "exact_utr",
                    tx.tx_id,
                    tx.ref_id,
                    f"App REVERSED while bank settled ₹{bank.amount:.2f}.",
                    amount=tx.amount,
                    amount_delta=bank.amount,
                    lag_hours=lag_h,
                    matched_ids=(bank.bank_id,),
                )
            elif diff > cfg.rounding_tolerance_inr:
                emit(
                    "AMOUNT_MISMATCH",
                    "MEDIUM",
                    "exact_utr",
                    tx.tx_id,
                    tx.ref_id,
                    f"UPI ₹{tx.amount:.2f} vs Bank ₹{bank.amount:.2f} (Δ ₹{diff:.2f}).",
                    amount=tx.amount,
                    amount_delta=diff,
                    lag_hours=lag_h,
                    matched_ids=(bank.bank_id,),
                )
            elif diff > 0:
                emit(
                    "ROUNDING_DIFF",
                    "LOW",
                    "exact_utr",
                    tx.tx_id,
                    tx.ref_id,
                    f"Rounding delta ₹{diff:.2f} within tolerance ₹{cfg.rounding_tolerance_inr:.2f}.",
                    amount=tx.amount,
                    amount_delta=diff,
                    lag_hours=lag_h,
                    matched_ids=(bank.bank_id,),
                )
                match_links.append(
                    MatchLink("exact_rounding", 0.98, (tx.tx_id,), (bank.bank_id,), (tx.ref_id,), tx.amount, bank.amount, lag_h, "Within tolerance")
                )
            else:
                clean += 1
                match_links.append(
                    MatchLink("exact_utr", 1.0, (tx.tx_id,), (bank.bank_id,), (tx.ref_id,), tx.amount, bank.amount, lag_h, "Exact UTR & INR match")
                )

            if bank.status in SETTLED_STATES and lag_h > cfg.settlement_sla_hours:
                sla_breaches += 1
                emit(
                    "SLA_BREACH",
                    "LOW",
                    "settlement_sla",
                    tx.tx_id,
                    tx.ref_id,
                    f"Settlement lag {lag_h:.1f}h exceeds SLA {cfg.settlement_sla_hours:.1f}h.",
                    amount=tx.amount,
                    lag_hours=lag_h,
                    matched_ids=(bank.bank_id,),
                )

        # Stage 2: Refund / Chargeback reversal pairing against original debit (by merchant + amount)
        debits_by_merchant: dict[str, list[UpiTransaction]] = defaultdict(list)
        for tx in upi_rows:
            if tx.tx_type == "DEBIT" and tx.status in SETTLED_STATES:
                debits_by_merchant[tx.merchant.lower()].append(tx)
        for tx in upi_rows:
            if tx.tx_type in {"REFUND", "CHARGEBACK"} and tx.status in SETTLED_STATES:
                cands = debits_by_merchant.get(tx.merchant.lower(), [])
                paired = next((d for d in cands if d.tx_date <= tx.tx_date and d.amount + 0.01 >= tx.amount), None)
                if paired:
                    refund_pairs += 1
                    match_links.append(
                        MatchLink("refund_pair", 0.92, (paired.tx_id, tx.tx_id), (), (paired.ref_id, tx.ref_id), tx.amount, tx.amount, None, f"Paired {tx.tx_type.lower()} to debit {paired.tx_id}")
                    )
                elif tx.tx_type == "CHARGEBACK":
                    emit(
                        "CHARGEBACK_UNMATCHED",
                        "HIGH",
                        "refund_pairing",
                        tx.tx_id,
                        tx.ref_id,
                        f"Chargeback ₹{tx.amount:.2f} for {tx.merchant} has no prior debit in window.",
                        amount=tx.amount,
                    )

        # Collect genuinely unmatched settled bank rows for Stage 3 (split) and Stage 4 (fuzzy)
        unmatched_banks = [b for b in bank_rows if b.bank_id not in matched_bank_ids and b.ref_id not in seen_refs]
        still_unmatched_upi: list[UpiTransaction] = []

        # Stage 3: Split-payment aggregation (1 bank settlement == sum of 2..split_max_legs UPI debits on same day)
        if cfg.enable_split_matching and unmatched_banks and unmatched_upi:
            upi_by_day: dict[str, list[UpiTransaction]] = defaultdict(list)
            for tx in unmatched_upi:
                if tx.status in SETTLED_STATES and tx.tx_type == "DEBIT" and tx.amount > 0:
                    upi_by_day[tx.tx_date.strftime("%Y-%m-%d")].append(tx)
            for bk in list(unmatched_banks):
                day_key = bk.tx_date.strftime("%Y-%m-%d")
                pool = [u for u in upi_by_day.get(day_key, []) if u.tx_id not in matched_upi and u.amount < bk.amount]
                if len(pool) < 2 or len(pool) > 16:
                    continue
                found_combo = _find_split_combo(pool, bk.amount, cfg.rounding_tolerance_inr, cfg.split_max_legs)
                if found_combo:
                    split_matches += 1
                    matched_bank_ids.add(bk.bank_id)
                    seen_refs.add(bk.ref_id)
                    u_ids = tuple(u.tx_id for u in found_combo)
                    for u in found_combo:
                        matched_upi.add(u.tx_id)
                    match_links.append(
                        MatchLink(
                            "split_payment",
                            0.88,
                            u_ids,
                            (bk.bank_id,),
                            (bk.ref_id,),
                            sum(u.amount for u in found_combo),
                            bk.amount,
                            None,
                            f"Aggregated {len(found_combo)} split legs into bank {bk.bank_id}",
                        )
                    )
            unmatched_banks = [b for b in unmatched_banks if b.bank_id not in matched_bank_ids]

        # Stage 4: Fuzzy amount + time-window + merchant similarity matching
        if cfg.enable_fuzzy_matching and unmatched_banks:
            banks_by_amt: dict[int, list[BankSettlement]] = defaultdict(list)
            for bk in unmatched_banks:
                banks_by_amt[round(bk.amount * 100)].append(bk)

            tol_paise = round(cfg.rounding_tolerance_inr * 100)
            for tx in unmatched_upi:
                if tx.tx_id in matched_upi:
                    continue
                if tx.status not in SETTLED_STATES:
                    continue
                target_paise = round(tx.amount * 100)
                best_bk: BankSettlement | None = None
                best_sim = 0.0
                for delta_p in range(-tol_paise, tol_paise + 1):
                    for bk in banks_by_amt.get(target_paise + delta_p, []):
                        if bk.bank_id in matched_bank_ids:
                            continue
                        dt_min = abs((bk.tx_date - tx.tx_date).total_seconds()) / 60.0
                        if dt_min > cfg.fuzzy_window_minutes:
                            continue
                        hint = bk.merchant_hint or bk.narration
                        if not hint:
                            continue
                        sim = merchant_similarity(tx.merchant, hint, vpa=tx.vpa)
                        if sim >= cfg.merchant_similarity_threshold and sim > best_sim:
                            best_sim = sim
                            best_bk = bk
                if best_bk is not None:
                    fuzzy_matches += 1
                    matched_upi.add(tx.tx_id)
                    matched_bank_ids.add(best_bk.bank_id)
                    seen_refs.add(best_bk.ref_id)
                    lag_h = max(0.0, (best_bk.tx_date - tx.tx_date).total_seconds() / 3600.0)
                    lag_hours_samples.append(lag_h)
                    match_links.append(
                        MatchLink("fuzzy_window", best_sim, (tx.tx_id,), (best_bk.bank_id,), (tx.ref_id, best_bk.ref_id), tx.amount, best_bk.amount, lag_h, f"Merchant similarity {best_sim:.2f}")
                    )
                    if best_sim < 0.85:
                        emit(
                            "FUZZY_MATCH_REVIEW",
                            "LOW",
                            "fuzzy_matching",
                            tx.tx_id,
                            tx.ref_id,
                            f"Fuzzy matched to {best_bk.bank_id} ({best_bk.ref_id}) with similarity {best_sim:.2f}.",
                            amount=tx.amount,
                            matched_ids=(best_bk.bank_id,),
                        )
                else:
                    still_unmatched_upi.append(tx)
        else:
            still_unmatched_upi = [u for u in unmatched_upi if u.tx_id not in matched_upi]

        # Stage 6: Missing-in-bank & orphan bank entries
        for tx in still_unmatched_upi:
            if tx.ref_id and tx.status in SETTLED_STATES:
                emit(
                    "MISSING_IN_BANK",
                    "HIGH",
                    "orphan_audit",
                    tx.tx_id,
                    tx.ref_id,
                    f"No bank settlement found for ref_id {tx.ref_id} (₹{tx.amount:.2f}).",
                    amount=tx.amount,
                )

        for ref, bank in bank_by_ref.items():
            if ref not in seen_refs:
                emit(
                    "ORPHAN_BANK_ENTRY",
                    "MEDIUM",
                    "orphan_audit",
                    bank.bank_id,
                    ref,
                    f"Bank ref_id {ref} (₹{bank.amount:.2f}) absent from UPI ledger.",
                    amount=bank.amount,
                )

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        total_input = len(upi_rows) + len(bank_rows)
        rps = (total_input / (elapsed_ms / 1000.0)) if elapsed_ms > 0 else 0.0
        denom = max(1, len(upi_rows))
        match_rate = round((clean + fuzzy_matches + split_matches) / denom, 4)

        counts = dict(Counter(f.code for f in findings))
        return ReconciliationReport(
            batch_id=_compute_batch_id(upi_rows, bank_rows),
            batch_label=batch_label,
            summary={
                "upi_rows": len(upi_rows),
                "bank_rows": len(bank_rows),
                "clean_matches": clean,
                "fuzzy_matches": fuzzy_matches,
                "split_matches": split_matches,
                "refund_pairs": refund_pairs,
                "findings_count": len(findings),
                "gross_spend": gross,
                "total_refunds": refunds,
                "net_spend": round(gross - refunds, 2),
                "match_rate": match_rate,
                "quarantined_upi_rows": quarantined_upi,
                "quarantined_bank_rows": quarantined_bank,
                "sla_breach_count": sla_breaches,
                "avg_settlement_lag_hours": round(sum(lag_hours_samples) / len(lag_hours_samples), 2) if lag_hours_samples else None,
                "p95_settlement_lag_hours": round(_percentile(lag_hours_samples, 95.0), 2) if lag_hours_samples else None,
                "processing_ms": round(elapsed_ms, 2),
                "rows_per_sec": round(rps, 1),
            },
            monthly_totals=dict(sorted(monthly.items())),
            category_totals=dict(sorted(cats.items(), key=lambda kv: kv[1], reverse=True)),
            anomaly_counts=counts,
            findings=findings,
            match_links=match_links,
            stage_counts=dict(stage_counts),
        )


def _find_split_combo(
    pool: list[UpiTransaction],
    target: float,
    tolerance: float,
    max_legs: int,
) -> list[UpiTransaction] | None:
    """Bounded DFS subset-sum solver matching 2..max_legs UPI transactions to one settlement."""
    target_paise = round(target * 100)
    tol_paise = round(tolerance * 100)
    ordered = sorted(pool, key=lambda u: u.amount, reverse=True)
    chosen: list[UpiTransaction] = []

    def dfs(start: int, running: int) -> bool:
        if len(chosen) >= 2 and abs(running - target_paise) <= tol_paise:
            return True
        if len(chosen) >= max_legs or running > target_paise + tol_paise:
            return False
        for i in range(start, len(ordered)):
            val = round(ordered[i].amount * 100)
            chosen.append(ordered[i])
            if dfs(i + 1, running + val):
                return True
            chosen.pop()
        return False

    return chosen if dfs(0, 0) else None


def evaluate_against_ground_truth(
    report: ReconciliationReport,
    ground_truth: dict[str, list[str]],
) -> dict[str, Any]:
    """Compute Precision, Recall, F1, and MCC comparing detected anomalies to labeled ground truth."""
    predicted = {(f.tx_id, f.code) for f in report.findings if f.code not in {"HIGH_VALUE_ALERT", "ROUNDING_DIFF", "SLA_BREACH", "FUZZY_MATCH_REVIEW"}}
    expected: set[tuple[str, str]] = set()
    for code, tx_ids in ground_truth.items():
        for tid in tx_ids:
            expected.add((tid, code))

    tp = len(predicted & expected)
    fp = len(predicted - expected)
    fn = len(expected - predicted)
    universe = max(int(str(report.summary["upi_rows"])) + int(str(report.summary["bank_rows"])), tp + fp + fn)
    tn = max(0, universe - tp - fp - fn)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    mcc_den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = ((tp * tn) - (fp * fn)) / mcc_den if mcc_den > 0 else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "mcc": round(mcc, 4),
    }
