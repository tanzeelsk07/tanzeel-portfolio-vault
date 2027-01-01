"""Multi-bank and UPI statement parser suite."""

from .axis import AxisBankParser
from .base import (
    IST,
    BaseStatementParser,
    ParseResult,
    extract_merchant_from_narration,
    extract_ref_id,
    extract_vpa,
    infer_category,
    normalize_header,
    normalize_status,
    normalize_text,
    normalize_tx_type,
    parse_inr_amount,
    parse_ist_datetime,
)
from .generic import GenericBankParser, GenericUpiParser
from .gpay import GPayParser
from .hdfc import HdfcBankParser
from .icici import IciciBankParser
from .kotak import KotakBankParser
from .paytm import PaytmParser
from .phonepe import PhonePeParser
from .registry import (
    detect_institution,
    get_parser,
    list_parsers,
    parse_bank_file,
    parse_bank_text,
    parse_upi_file,
    parse_upi_text,
)
from .sbi import SbiBankParser

__all__ = [
    "IST",
    "AxisBankParser",
    "BaseStatementParser",
    "GPayParser",
    "GenericBankParser",
    "GenericUpiParser",
    "HdfcBankParser",
    "IciciBankParser",
    "KotakBankParser",
    "ParseResult",
    "PaytmParser",
    "PhonePeParser",
    "SbiBankParser",
    "detect_institution",
    "extract_merchant_from_narration",
    "extract_ref_id",
    "extract_vpa",
    "get_parser",
    "infer_category",
    "list_parsers",
    "normalize_header",
    "normalize_status",
    "normalize_text",
    "normalize_tx_type",
    "parse_bank_file",
    "parse_bank_text",
    "parse_inr_amount",
    "parse_ist_datetime",
    "parse_upi_file",
    "parse_upi_text",
]
