from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Dict, List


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


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    tx_id: str
    ref_id: str
    detail: str

    def to_dict(self) -> Dict[str, str]:
        return asdict(self)


@dataclass
class ReconciliationReport:
    summary: Dict[str, object]
    monthly_totals: Dict[str, float]
    category_totals: Dict[str, float]
    anomaly_counts: Dict[str, int]
    findings: List[Finding]

    def to_dict(self) -> Dict[str, object]:
        return {
            "summary": self.summary,
            "monthly_totals": self.monthly_totals,
            "category_totals": self.category_totals,
            "anomaly_counts": self.anomaly_counts,
            "findings": [f.to_dict() for f in self.findings],
        }
