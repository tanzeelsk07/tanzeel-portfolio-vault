"""Explainable anomaly risk scoring with stable reason codes and remediation advice."""

from __future__ import annotations

from dataclasses import dataclass

_BASE_SCORES: dict[str, tuple[int, str, str]] = {
    "PENDING_VS_SETTLED": (88, "STATE_MISMATCH_SETTLEMENT", "Hold payout confirmation; query NPCI/bank settlement status API before closing ticket."),
    "REVERSAL_STILL_DEBITED": (82, "REVERSAL_SETTLEMENT_DRIFT", "Raise UPI chargeback/auto-reversal dispute with acquiring bank referencing UTR/RRN."),
    "CHARGEBACK_UNMATCHED": (80, "DISPUTE_EVIDENCE_MISSING", "Match chargeback reference to original debit and assemble merchant proof."),
    "DUPLICATE_DEBIT": (76, "VELOCITY_DUPLICATE_DEBIT", "Confirm customer did not tap twice; initiate automated refund for duplicate debit."),
    "MISSING_IN_BANK": (72, "UNSETTLED_MISSING_BANK", "Check T+1 settlement batch cut-off; escalate to payment aggregator if still missing."),
    "NEGATIVE_AMOUNT": (70, "INVALID_SIGNED_AMOUNT", "Quarantine transaction and verify source sign convention."),
    "AMOUNT_MISMATCH": (56, "SETTLEMENT_AMOUNT_DELTA", "Inspect convenience fee, GST, or partial capture adjustment against bank credit."),
    "ORPHAN_BANK_ENTRY": (52, "UNMAPPED_BANK_CREDIT", "Cross-check alternate wallet export or manual NEFT/IMPS entry for matching UTR."),
    "SLA_BREACH": (48, "SETTLEMENT_SLA_EXCEEDED", "Log SLA breach against issuing bank cohort and notify ops queue."),
    "FUZZY_MATCH_REVIEW": (30, "LOW_CONFIDENCE_FUZZY", "Verify merchant alias and timestamp window before locking automatic match."),
    "ROUNDING_DIFF": (15, "PAISA_ROUNDING_DELTA", "Auto-reconcile within tolerance and book delta to rounding ledger."),
    "HIGH_VALUE_ALERT": (22, "HIGH_VALUE_THRESHOLD", "Route transaction through secondary reviewer sign-off."),
}


@dataclass(frozen=True)
class RiskAssessment:
    score: int
    reason_codes: tuple[str, ...]
    recommended_action: str


def score_anomaly(
    code: str,
    *,
    amount: float = 0.0,
    amount_delta: float = 0.0,
    lag_hours: float = 0.0,
    high_value_threshold: float = 10_000.0,
    sla_hours: float = 48.0,
) -> RiskAssessment:
    """Compute an explainable 0..100 risk score and reason-code tuple."""
    base, primary_reason, action = _BASE_SCORES.get(code, (40, "UNCLASSIFIED_ANOMALY", "Inspect ledger records manually."))
    reasons: list[str] = [primary_reason]
    score = base

    if amount >= high_value_threshold:
        score += 10
        reasons.append("EXCEEDS_HIGH_VALUE_LIMIT")
    if amount_delta >= 500.0:
        score += 8
        reasons.append("LARGE_INR_DISCREPANCY")
    elif amount_delta >= 50.0:
        score += 4
        reasons.append("MATERIAL_INR_DELTA")
    if lag_hours > sla_hours:
        score += 6
        reasons.append("EXCEEDS_SETTLEMENT_SLA")
    return RiskAssessment(
        score=max(0, min(100, score)),
        reason_codes=tuple(reasons),
        recommended_action=action,
    )
