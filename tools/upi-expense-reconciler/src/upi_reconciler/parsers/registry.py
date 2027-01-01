"""Institution parser registry with automatic header-fingerprint detection."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from ..exceptions import UnsupportedInstitutionError
from ..models import BankSettlement, UpiTransaction
from ..schemas import ParserInfoSchema
from .axis import AxisBankParser
from .base import BaseStatementParser, ParseResult, detect_file_format, load_raw_rows_from_text
from .generic import GenericBankParser, GenericUpiParser
from .gpay import GPayParser
from .hdfc import HdfcBankParser
from .icici import IciciBankParser
from .kotak import KotakBankParser
from .paytm import PaytmParser
from .phonepe import PhonePeParser
from .sbi import SbiBankParser

_ALL_PARSERS: tuple[BaseStatementParser[Any], ...] = (
    HdfcBankParser(),
    SbiBankParser(),
    IciciBankParser(),
    AxisBankParser(),
    KotakBankParser(),
    PhonePeParser(),
    GPayParser(),
    PaytmParser(),
    GenericUpiParser(),
    GenericBankParser(),
)

_BY_NAME: dict[str, BaseStatementParser[Any]] = {p.institution: p for p in _ALL_PARSERS}


def list_parsers() -> list[ParserInfoSchema]:
    return [
        ParserInfoSchema(
            institution=p.institution,
            kind=p.kind,
            supported_formats=list(p.supported_formats),
            required_aliases=list(p.signature_headers),
            sample_headers=list(p.expected_columns),
        )
        for p in _ALL_PARSERS
    ]


def get_parser(institution: str) -> BaseStatementParser[Any]:
    key = institution.strip().lower()
    if key not in _BY_NAME:
        supported = ", ".join(sorted(_BY_NAME))
        raise UnsupportedInstitutionError(f"Unsupported institution {institution!r}. Supported: {supported}")
    return _BY_NAME[key]


def detect_institution(headers: Iterable[str], *, kind: str | None = None) -> tuple[str, str, float, list[str]]:
    header_list = list(headers)
    best_parser: BaseStatementParser[Any] | None = None
    best_score = -1.0
    best_matched: list[str] = []
    for parser in _ALL_PARSERS:
        if kind and parser.kind != kind:
            continue
        score, matched = parser.match_score(header_list)
        if score > best_score:
            best_score = score
            best_parser = parser
            best_matched = matched
    if best_parser is None or best_score <= 0.0:
        fallback = "generic_bank" if kind == "bank" else "generic_upi"
        return fallback, _BY_NAME[fallback].kind, 0.0, []
    return best_parser.institution, best_parser.kind, round(best_score, 4), best_matched


def parse_upi_file(path: Path, *, institution: str = "auto") -> ParseResult[UpiTransaction]:
    fmt = detect_file_format(path)
    raw = BaseStatementParser._read_text_resilient(path)
    return parse_upi_text(raw, file_format=fmt, institution=institution)


def parse_bank_file(path: Path, *, institution: str = "auto") -> ParseResult[BankSettlement]:
    fmt = detect_file_format(path)
    raw = BaseStatementParser._read_text_resilient(path)
    return parse_bank_text(raw, file_format=fmt, institution=institution)


def parse_upi_text(content: str, *, file_format: str = "csv", institution: str = "auto") -> ParseResult[UpiTransaction]:
    if institution == "auto":
        headers, _ = load_raw_rows_from_text(content, file_format=file_format)
        detected, _, _, _ = detect_institution(headers, kind="upi")
        parser = get_parser(detected)
    else:
        parser = get_parser(institution)
    res: ParseResult[UpiTransaction] = parser.parse_text(content, file_format=file_format)
    return res


def parse_bank_text(content: str, *, file_format: str = "csv", institution: str = "auto") -> ParseResult[BankSettlement]:
    if institution == "auto":
        headers, _ = load_raw_rows_from_text(content, file_format=file_format)
        detected, _, _, _ = detect_institution(headers, kind="bank")
        parser = get_parser(detected)
    else:
        parser = get_parser(institution)
    res: ParseResult[BankSettlement] = parser.parse_text(content, file_format=file_format)
    return res
