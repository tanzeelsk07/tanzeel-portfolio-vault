"""Numerical, INR/currency (lakhs/crores), percentage, date, and legal entity extraction."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..multilingual.unicode_norm import normalize_digits

_NUMBER_RE = re.compile(r"\b\d+(?:,\d{2,3})*(?:\.\d+)?\b")
_CURRENCY_RE = re.compile(
    r"(?:₹|Rs\.?|INR|रुपये|रुपए)\s*(\d+(?:,\d{2,3})*(?:\.\d+)?)\s*(crores?|cr\.?|lakhs?|lacs?|thousand|k|करोड़|करोड|लाख|हजार)?",
    re.IGNORECASE,
)
_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|percent|प्रतिशत|टक्के)", re.IGNORECASE)
_DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})\b",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_GSTIN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\d[Z][A-Z0-9]\b")
_REGULATORS_RE = re.compile(r"\b(?:RBI|SEBI|IRDAI|DPDP|GDPR|CCPA|CPA|CCPA-IN|CERT-IN|ISO)\b")

_MULTIPLIERS: dict[str, float] = {
    "crore": 10_000_000.0,
    "crores": 10_000_000.0,
    "cr": 10_000_000.0,
    "cr.": 10_000_000.0,
    "करोड़": 10_000_000.0,
    "करोड": 10_000_000.0,
    "lakh": 100_000.0,
    "lakhs": 100_000.0,
    "lac": 100_000.0,
    "lacs": 100_000.0,
    "लाख": 100_000.0,
    "thousand": 1_000.0,
    "k": 1_000.0,
    "हजार": 1_000.0,
}


@dataclass(frozen=True)
class ExtractedEntities:
    numbers: frozenset[str]
    currencies: frozenset[float]
    percentages: frozenset[str]
    dates: frozenset[str]
    regulators: frozenset[str]
    emails: frozenset[str]
    pans: frozenset[str]
    gstins: frozenset[str]

    def to_summary_dict(self) -> dict[str, list[str]]:
        return {
            "numbers": sorted(self.numbers),
            "currencies_inr": [f"{v:.2f}" for v in sorted(self.currencies)],
            "percentages": sorted(self.percentages),
            "dates": sorted(self.dates),
            "regulators": sorted(self.regulators),
            "emails": sorted(self.emails),
            "pans": sorted(self.pans),
            "gstins": sorted(self.gstins),
        }


def _strip_commas(val: str) -> str:
    cleaned = val.replace(",", "")
    if "." in cleaned:
        num = float(cleaned)
        return str(int(num)) if num.is_integer() else f"{num:g}"
    return cleaned.lstrip("0") or "0"


def extract_numbers(text: str) -> frozenset[str]:
    norm = normalize_digits(text)
    return frozenset(_strip_commas(m.group(0)) for m in _NUMBER_RE.finditer(norm))


def extract_currencies(text: str) -> frozenset[float]:
    norm = normalize_digits(text)
    values: set[float] = set()
    for match in _CURRENCY_RE.finditer(norm):
        base = float(match.group(1).replace(",", ""))
        unit = (match.group(2) or "").lower().strip()
        mult = _MULTIPLIERS.get(unit, 1.0)
        values.add(round(base * mult, 2))
    return frozenset(values)


def extract_dates(text: str) -> frozenset[str]:
    norm = normalize_digits(text)
    return frozenset(re.sub(r"\s+", " ", m.group(0).strip().lower()) for m in _DATE_RE.finditer(norm))


def extract_entities(text: str) -> ExtractedEntities:
    norm = normalize_digits(text)
    return ExtractedEntities(
        numbers=extract_numbers(norm),
        currencies=extract_currencies(norm),
        percentages=frozenset(_strip_commas(m.group(1)) for m in _PERCENT_RE.finditer(norm)),
        dates=extract_dates(norm),
        regulators=frozenset(m.group(0) for m in _REGULATORS_RE.finditer(norm)),
        emails=frozenset(m.group(0).lower() for m in _EMAIL_RE.finditer(norm)),
        pans=frozenset(m.group(0) for m in _PAN_RE.finditer(norm)),
        gstins=frozenset(m.group(0) for m in _GSTIN_RE.finditer(norm)),
    )
