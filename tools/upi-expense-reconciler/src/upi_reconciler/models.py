"""Immutable domain models with backward compatibility for v2.x callers."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class UpiTransaction:
    tx_id: str
    ref_id: str
    tx_date: datetime
    merchant: str
    category: str
    tx_type: str
    status: str
    amount: float
    vpa: str = ""
    institution: str = "generic_upi"
    currency: str = "INR"
    row_number: int = 0

    @property
    def month(self) -> str:
        return self.tx_date.strftime("%Y-%m")


@dataclass(frozen=True)
class BankSettlement:
    bank_id: str
    ref_id: str
    tx_date: datetime
    status: str
    amount: float
    institution: str = "generic_bank"
    narration: str = ""
    merchant_hint: str = ""
    currency: str = "INR"
    row_number: int = 0


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    tx_id: str
    ref_id: str
    detail: str
    stage: str = "reconcile"
    risk_score: int = 0
    reason_codes: tuple[str, ...] = ()
    recommended_action: str = ""
    amount_delta: float = 0.0
    matched_ids: tuple[str, ...] = ()
    finding_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["reason_codes"] = list(self.reason_codes)
        payload["matched_ids"] = list(self.matched_ids)
        return payload


@dataclass(frozen=True)
class MatchLink:
    match_type: str
    confidence: float
    upi_tx_ids: tuple[str, ...]
    bank_ids: tuple[str, ...]
    ref_ids: tuple[str, ...]
    amount_upi: float
    amount_bank: float
    settlement_lag_hours: float | None = None
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "match_type": self.match_type,
            "confidence": round(self.confidence, 4),
            "upi_tx_ids": list(self.upi_tx_ids),
            "bank_ids": list(self.bank_ids),
            "ref_ids": list(self.ref_ids),
            "amount_upi": round(self.amount_upi, 2),
            "amount_bank": round(self.amount_bank, 2),
            "settlement_lag_hours": (
                round(self.settlement_lag_hours, 2)
                if self.settlement_lag_hours is not None
                else None
            ),
            "note": self.note,
        }


@dataclass
class ReconciliationReport:
    summary: dict[str, object]
    monthly_totals: dict[str, float]
    category_totals: dict[str, float]
    anomaly_counts: dict[str, int]
    findings: list[Finding]
    match_links: list[MatchLink] = field(default_factory=list)
    stage_counts: dict[str, int] = field(default_factory=dict)
    batch_id: str = ""
    batch_label: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "batch_id": self.batch_id,
            "batch_label": self.batch_label,
            "summary": self.summary,
            "monthly_totals": self.monthly_totals,
            "category_totals": self.category_totals,
            "anomaly_counts": self.anomaly_counts,
            "stage_counts": self.stage_counts,
            "findings": [f.to_dict() for f in self.findings],
            "match_links": [m.to_dict() for m in self.match_links],
        }
