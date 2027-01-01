"""Resilient base parser primitives for Indian bank & UPI exports (CSV/TSV/JSON)."""

from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from abc import ABC, abstractmethod
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Generic, TypeVar

from ..models import BankSettlement, UpiTransaction
from ..schemas import QuarantineRow

IST = timezone(timedelta(hours=5, minutes=30), name="IST")

_REF_RRN_RE = re.compile(r"\b(\d{12})\b")
_REF_TOKEN_RE = re.compile(r"\b(REF[-_]?\d{3,}|UTR[A-Z0-9]{6,}|RRN[-_]?\d{6,})\b", re.IGNORECASE)
_VPA_RE = re.compile(r"([a-zA-Z0-9.\-_]{2,}@[a-zA-Z]{2,})")
_WHITESPACE_RE = re.compile(r"\s+")
_CURRENCY_RE = re.compile(r"(?:INR|Rs\.?|₹|\u20b9|\s|,)", re.IGNORECASE)

_DATETIME_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d %H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%d/%m/%y %H:%M:%S",
    "%d/%m/%y %H:%M",
    "%d/%m/%y",
    "%d-%m-%Y %H:%M:%S",
    "%d-%m-%Y %H:%M",
    "%d-%m-%Y",
    "%d-%b-%Y %H:%M:%S",
    "%d-%b-%Y %H:%M",
    "%d-%b-%Y",
    "%d %b %Y, %I:%M %p",
    "%d %b %Y %I:%M %p",
    "%d %b %Y %H:%M:%S",
    "%d %b %Y",
    "%b %d, %Y %I:%M %p",
    "%m/%d/%Y %H:%M:%S",
    "%m/%d/%Y",
)

T = TypeVar("T", UpiTransaction, BankSettlement)


@dataclass
class ParseResult(Generic[T]):
    """Structured parse output including quarantined malformed rows and schema drift."""

    institution: str
    kind: str
    records: list[T]
    quarantined: list[QuarantineRow] = field(default_factory=list)
    observed_columns: list[str] = field(default_factory=list)
    expected_columns: list[str] = field(default_factory=list)
    missing_columns: list[str] = field(default_factory=list)
    extra_columns: list[str] = field(default_factory=list)
    raw_rows: list[dict[str, str]] = field(default_factory=list)

    @property
    def total_rows(self) -> int:
        return len(self.records) + len(self.quarantined)


def normalize_header(header: str) -> str:
    cleaned = unicodedata.normalize("NFKC", header or "").replace("\ufeff", "").strip().lower()
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned).strip("_")
    return cleaned


def normalize_text(value: str | None) -> str:
    if value is None:
        return ""
    cleaned = unicodedata.normalize("NFKC", str(value)).replace("\u00a0", " ")
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def parse_inr_amount(raw: object) -> float:
    """Parse INR amounts handling ₹, Rs., INR, Indian lakh/crore commas, and (amount) negatives."""
    if raw is None:
        raise ValueError("Missing amount")
    if isinstance(raw, (int, float, Decimal)):
        val = float(raw)
        if val != val or val in (float("inf"), float("-inf")):
            raise ValueError(f"Non-finite amount: {raw!r}")
        return round(val, 2)
    text = normalize_text(str(raw))
    if not text or text in {"-", "--", "NA", "N/A", "null", "None"}:
        raise ValueError(f"Empty amount: {raw!r}")
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]
    upper = text.upper()
    if upper.endswith("DR") or upper.endswith("CR"):
        text = text[:-2]
    text = _CURRENCY_RE.sub("", text).strip()
    if not text:
        raise ValueError(f"Unparseable amount: {raw!r}")
    try:
        dec = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid INR amount: {raw!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"Non-finite amount: {raw!r}")
    val = float(-abs(dec) if negative else dec)
    return round(val, 2)


def parse_ist_datetime(raw: object) -> datetime:
    """Parse Indian bank/UPI timestamps into naive IST-normalized datetime objects."""
    if isinstance(raw, datetime):
        if raw.tzinfo is not None:
            return raw.astimezone(IST).replace(tzinfo=None)
        return raw
    text = normalize_text(str(raw) if raw is not None else "")
    if not text:
        raise ValueError("Missing timestamp")
    text = re.sub(r"\s+IST$", "+05:30", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+UTC$", "+00:00", text, flags=re.IGNORECASE)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    for fmt in _DATETIME_FORMATS:
        try:
            dt = datetime.strptime(text, fmt)
            if dt.tzinfo is not None:
                return dt.astimezone(IST).replace(tzinfo=None)
            return dt
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is not None:
            return dt.astimezone(IST).replace(tzinfo=None)
        return dt
    except ValueError as exc:
        raise ValueError(f"Unsupported timestamp format: {raw!r}") from exc


def extract_ref_id(text: str) -> str:
    """Extract 12-digit NPCI RRN/UTR or explicit REF/UTR token from free-form narration."""
    norm = normalize_text(text)
    tok = _REF_TOKEN_RE.search(norm)
    if tok:
        return tok.group(1).upper()
    rrn = _REF_RRN_RE.search(norm)
    if rrn:
        return rrn.group(1)
    return ""


def extract_vpa(text: str) -> str:
    match = _VPA_RE.search(normalize_text(text))
    return match.group(1).lower() if match else ""


def extract_merchant_from_narration(narration: str) -> str:
    """Pull readable merchant token from UPI/IMPS narration formats like UPI/DR/1234/SWIGGY/."""
    norm = normalize_text(narration)
    if "/" in norm:
        parts = [p.strip() for p in norm.split("/") if p.strip()]
        for part in parts:
            up = part.upper()
            if up in {"UPI", "IMPS", "NEFT", "RTGS", "DR", "CR", "P2M", "P2A", "PAY", "TXN", "REV"}:
                continue
            if part.isdigit() and len(part) >= 6:
                continue
            if "@" in part:
                return part.split("@", 1)[0].replace(".", " ").replace("_", " ").title()
            if len(part) >= 2:
                return part.title()
    return norm[:64] if norm else "Unknown Merchant"


def normalize_status(raw: str, *, default: str = "COMPLETED") -> str:
    val = normalize_text(raw).upper()
    if not val:
        return default
    if val in {"SUCCESS", "SUCCESSFUL", "COMPLETED", "COMPLETE", "PAID", "DEBITED", "CREDITED"}:
        return "COMPLETED"
    if val in {"SETTLED", "CLEARED", "POSTED"}:
        return "SETTLED"
    if val in {"PENDING", "PROCESSING", "IN_PROGRESS", "INITIATED", "HOLD", "AWAITING"}:
        return "PENDING"
    if val in {"REVERSED", "REFUNDED", "CHARGEBACK", "REVERSAL"}:
        return "REVERSED"
    if val in {"FAILED", "FAILURE", "DECLINED", "REJECTED", "EXPIRED", "CANCELLED"}:
        return "FAILED"
    return val


def normalize_tx_type(raw: str, *, narration: str = "", default: str = "DEBIT") -> str:
    val = normalize_text(raw).upper()
    hint = normalize_text(narration).upper()
    if any(k in val for k in ("CHARGEBACK", "DISPUTE")):
        return "CHARGEBACK"
    if any(k in val for k in ("REFUND", "CASHBACK")):
        return "REFUND"
    if "REVERSAL" in val or val == "REV":
        return "REVERSAL"
    if val in {"DEBIT", "DR", "PAID", "PAYMENT", "SENT", "PURCHASE"}:
        return "DEBIT"
    if val in {"CREDIT", "CR", "RECEIVED"}:
        return "REFUND" if "REFUND" in hint else "CREDIT"
    if "REFUND" in hint:
        return "REFUND"
    if "CHARGEBACK" in hint:
        return "CHARGEBACK"
    return default


def infer_category(merchant: str, explicit: str = "") -> str:
    cleaned = normalize_text(explicit)
    if cleaned and cleaned.lower() not in {"na", "n/a", "none", "unknown", "other", "misc"}:
        return cleaned.title() if cleaned.islower() or cleaned.isupper() else cleaned
    low = merchant.lower()
    mapping: tuple[tuple[tuple[str, ...], str], ...] = (
        (("freshmart", "bigbasket", "blinkit", "zepto", "dmart", "grocer", "supermarket", "jiomart"), "Groceries"),
        (("swiggy", "zomato", "cafe", "bistro", "restaurant", "starbucks", "roast", "bakery", "domino"), "Dining"),
        (("metro", "uber", "ola", "rapido", "quickcab", "irctc", "indigo", "fuel", "hpcl", "bpcl"), "Transport"),
        (("fibernet", "airtel", "jio", "bescom", "electricity", "water", "gas", "broadband", "isp"), "Utilities"),
        (("cloud books", "udemy", "coursera", "books", "academy", "school", "tuition", "college"), "Education"),
        (("pixel", "aws", "github", "adobe", "microsoft", "google", "software", "saas", "openai"), "Software"),
        (("apollo", "pharma", "1mg", "medplus", "hospital", "clinic", "health", "diagnostic"), "Healthcare"),
        (("amazon", "flipkart", "myntra", "ajio", "nykaa", "meesho", "croma", "reliance digital"), "Shopping"),
    )
    for keywords, category in mapping:
        if any(kw in low for kw in keywords):
            return category
    return "General"


def load_raw_rows_from_text(content: str, *, file_format: str = "csv") -> tuple[list[str], list[dict[str, str]]]:
    """Read CSV, TSV, or JSON array/object-wrapped records into normalized header dicts."""
    fmt = file_format.lower().lstrip(".")
    stripped = content.lstrip("\ufeff")
    if fmt == "json":
        data = json.loads(stripped)
        if isinstance(data, dict):
            for key in ("transactions", "records", "rows", "data", "items", "entries"):
                if isinstance(data.get(key), list):
                    data = data[key]
                    break
            else:
                data = [data]
        if not isinstance(data, list):
            raise ValueError("JSON input must be an array of objects or a wrapper object.")
        rows: list[dict[str, str]] = []
        headers_seen: list[str] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            row_dict: dict[str, str] = {}
            for k, v in item.items():
                nk = normalize_header(str(k))
                if nk not in headers_seen:
                    headers_seen.append(nk)
                row_dict[nk] = normalize_text(str(v)) if v is not None else ""
            rows.append(row_dict)
        return headers_seen, rows

    delimiter = "\t" if fmt == "tsv" else ","
    reader = csv.reader(io.StringIO(stripped), delimiter=delimiter)
    all_lines = list(reader)
    # Skip leading bank-statement metadata banner rows until a header line with >= 3 non-empty cells is found.
    header_idx = 0
    for idx, cols in enumerate(all_lines[:20]):
        non_empty = [c for c in cols if c.strip()]
        if len(non_empty) >= 3:
            header_idx = idx
            break
    if not all_lines:
        return [], []
    headers = [normalize_header(h) for h in all_lines[header_idx]]
    parsed: list[dict[str, str]] = []
    for line in all_lines[header_idx + 1 :]:
        if not any(cell.strip() for cell in line):
            continue
        row: dict[str, str] = {}
        for pos, h in enumerate(headers):
            if not h:
                continue
            row[h] = normalize_text(line[pos]) if pos < len(line) else ""
        parsed.append(row)
    return [h for h in headers if h], parsed


def detect_file_format(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".tsv":
        return "tsv"
    if ext == ".json":
        return "json"
    return "csv"


def pick(row: dict[str, str], aliases: Sequence[str], default: str = "") -> str:
    for key in aliases:
        val = row.get(key)
        if val:
            return val
    return default


def resolve_bank_amount(row: dict[str, str], *, amount_keys: Sequence[str], debit_keys: Sequence[str], credit_keys: Sequence[str]) -> tuple[float, str]:
    raw_amt = pick(row, amount_keys)
    if raw_amt:
        return abs(parse_inr_amount(raw_amt)), "DEBIT"
    raw_dr = pick(row, debit_keys)
    raw_cr = pick(row, credit_keys)
    if raw_dr:
        amt = abs(parse_inr_amount(raw_dr))
        if amt > 0:
            return amt, "DEBIT"
    if raw_cr:
        amt = abs(parse_inr_amount(raw_cr))
        if amt > 0:
            return amt, "CREDIT"
    raise ValueError("No non-empty amount/debit/credit column value")


class BaseStatementParser(ABC, Generic[T]):
    """Abstract base class for institution-specific CSV/TSV/JSON statement parsers."""

    institution: str = "generic"
    kind: str = "upi"  # "upi" | "bank"
    supported_formats: tuple[str, ...] = ("csv", "tsv", "json")
    expected_columns: tuple[str, ...] = ()
    signature_headers: tuple[str, ...] = ()

    def match_score(self, headers: Iterable[str]) -> tuple[float, list[str]]:
        norm = {normalize_header(h) for h in headers}
        matched = [sig for sig in self.signature_headers if sig in norm]
        if not self.signature_headers:
            return 0.0, []
        return len(matched) / len(self.signature_headers), matched

    @abstractmethod
    def parse_row(self, row: dict[str, str], row_number: int) -> T:
        """Convert one normalized raw row dict into a domain record."""

    def parse_text(self, content: str, *, file_format: str = "csv") -> ParseResult[T]:
        headers, raw_rows = load_raw_rows_from_text(content, file_format=file_format)
        missing = [c for c in self.expected_columns if c not in headers]
        extra = [c for c in headers if c not in self.expected_columns]
        records: list[T] = []
        quarantined: list[QuarantineRow] = []
        for idx, row in enumerate(raw_rows, start=1):
            try:
                records.append(self.parse_row(row, idx))
            except (ValueError, KeyError, TypeError) as exc:
                snippet = json.dumps(row, ensure_ascii=False)[:240]
                quarantined.append(
                    QuarantineRow(
                        row_number=idx,
                        institution=self.institution,
                        reason=str(exc),
                        raw_snippet=snippet,
                    )
                )
        return ParseResult(
            institution=self.institution,
            kind=self.kind,
            records=records,
            quarantined=quarantined,
            observed_columns=headers,
            expected_columns=list(self.expected_columns),
            missing_columns=missing,
            extra_columns=extra,
            raw_rows=raw_rows,
        )

    def parse_file(self, path: Path) -> ParseResult[T]:
        fmt = detect_file_format(path)
        content = self._read_text_resilient(path)
        return self.parse_text(content, file_format=fmt)

    @staticmethod
    def _read_text_resilient(path: Path) -> str:
        raw = path.read_bytes()
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                return raw.decode(encoding)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace")


def safe_json_row(row: dict[str, Any]) -> dict[str, str]:
    return {normalize_header(str(k)): normalize_text(str(v)) if v is not None else "" for k, v in row.items()}
