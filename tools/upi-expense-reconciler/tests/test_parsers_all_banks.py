"""Comprehensive tests for all 8 Indian bank/UPI parsers, currency, IST dates, and quarantine."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from upi_reconciler.exceptions import UnsupportedInstitutionError
from upi_reconciler.parsers import (
    detect_institution,
    extract_merchant_from_narration,
    extract_ref_id,
    extract_vpa,
    get_parser,
    infer_category,
    list_parsers,
    normalize_header,
    normalize_status,
    normalize_tx_type,
    parse_bank_file,
    parse_bank_text,
    parse_inr_amount,
    parse_ist_datetime,
    parse_upi_file,
    parse_upi_text,
)


def test_parse_inr_amount_variants() -> None:
    assert parse_inr_amount("₹1,842.50") == 1842.50
    assert parse_inr_amount("Rs. 1,25,000.00") == 125000.00
    assert parse_inr_amount("INR 450 Dr") == 450.00
    assert parse_inr_amount("350.00 CR") == 350.00
    assert parse_inr_amount("(500.25)") == -500.25
    assert parse_inr_amount(199.9) == 199.9
    for bad in (None, "", "-", "NA", "abc", float("nan"), float("inf")):
        with pytest.raises(ValueError):
            parse_inr_amount(bad)


def test_parse_ist_datetime_variants() -> None:
    assert parse_ist_datetime("2026-10-03 14:10:00 IST") == datetime(2026, 10, 3, 14, 10, 0)
    assert parse_ist_datetime("2026-10-03T08:40:00Z") == datetime(2026, 10, 3, 14, 10, 0)
    assert parse_ist_datetime("02/10/26") == datetime(2026, 10, 2, 0, 0)
    assert parse_ist_datetime("03-Oct-2026") == datetime(2026, 10, 3, 0, 0)
    assert parse_ist_datetime(datetime(2026, 10, 1, 9, 0)) == datetime(2026, 10, 1, 9, 0)
    for bad in ("", "not-a-date"):
        with pytest.raises(ValueError):
            parse_ist_datetime(bad)


def test_narration_and_normalization_helpers() -> None:
    assert extract_ref_id("UPI/DR/610000001001/SWIGGY/HDFC") == "610000001001"
    assert extract_ref_id("TXN REF-1099 cleared") == "REF-1099"
    assert extract_ref_id("no token here") == ""
    assert extract_vpa("Paid to swiggy@okicici now") == "swiggy@okicici"
    assert extract_merchant_from_narration("UPI/DR/610000001001/SWIGGY/PAY") == "Swiggy"
    assert extract_merchant_from_narration("UPI/DR/123456/fresh.mart@okaxis") == "Fresh Mart"
    assert normalize_header(" Chq./Ref.No. ") == "chq_ref_no"
    assert normalize_status("SUCCESSFUL") == "COMPLETED"
    assert normalize_status("PROCESSING") == "PENDING"
    assert normalize_status("REFUNDED") == "REVERSED"
    assert normalize_status("DECLINED") == "FAILED"
    assert normalize_status("CUSTOM_FLAG") == "CUSTOM_FLAG"
    assert normalize_tx_type("DR") == "DEBIT"
    assert normalize_tx_type("CR", narration="refund for order") == "REFUND"
    assert normalize_tx_type("DISPUTE") == "CHARGEBACK"
    assert normalize_tx_type("REV") == "REVERSAL"
    assert infer_category("Swiggy Foods", "") == "Dining"
    assert infer_category("Random Corner Shop", "misc") == "General"
    assert infer_category("Random Corner Shop", "Books") == "Books"


def test_all_eight_institution_sample_files(data_dir: Path) -> None:
    hdfc = parse_bank_file(data_dir / "hdfc_sample.csv", institution="auto")
    assert hdfc.institution == "hdfc"
    assert len(hdfc.records) == 2
    assert len(hdfc.quarantined) == 1
    assert hdfc.records[0].amount == 1842.50

    sbi = parse_bank_file(data_dir / "sbi_sample.csv", institution="auto")
    assert sbi.institution == "sbi" and len(sbi.records) == 2

    icici = parse_bank_file(data_dir / "icici_sample.csv", institution="auto")
    assert icici.institution == "icici" and icici.records[0].amount == 2450.75

    axis = parse_bank_file(data_dir / "axis_sample.csv", institution="auto")
    assert axis.institution == "axis" and axis.records[0].amount == 640.0

    kotak = parse_bank_file(data_dir / "kotak_sample.csv", institution="auto")
    assert kotak.institution == "kotak" and kotak.records[0].amount == 999.0

    phonepe = parse_upi_file(data_dir / "phonepe_sample.csv", institution="auto")
    assert phonepe.institution == "phonepe" and len(phonepe.records) == 2

    gpay = parse_upi_file(data_dir / "gpay_sample.csv", institution="auto")
    assert gpay.institution == "gpay" and gpay.records[0].merchant == "Metro Rail Pass"

    paytm = parse_upi_file(data_dir / "paytm_sample.tsv", institution="auto")
    assert paytm.institution == "paytm" and paytm.records[0].ref_id == "610000004001"
    ptm_extra = parse_upi_text(
        "Date\tActivity\tSource/Destination\tWallet Tx ID\tUPI Ref No.\tDebit\tCredit\tAmount\tStatus\n"
        "08/10/2026\tRefund: Swiggy\tswiggy@icici\tPTM-902\t610000004002\t\t250.00\t\tCOMPLETED\n"
        "09/10/2026\tPaid to Cafe\tcafe@ybl\tPTM-903\t610000004003\t\t\t120.00\tCOMPLETED\n",
        file_format="tsv",
        institution="paytm",
    )
    assert len(ptm_extra.records) == 2 and ptm_extra.records[0].tx_type == "REFUND"


def test_json_wrapper_and_encoding_fallback(tmp_path: Path) -> None:
    payload = {"transactions": [{"tx_id": "J1", "ref_id": "610000009999", "date": "2026-10-10 10:00", "merchant": "Café Roast", "category": "Dining", "type": "DEBIT", "status": "COMPLETED", "amount": "249.50"}]}
    res = parse_upi_text(json.dumps(payload), file_format="json", institution="generic_upi")
    assert len(res.records) == 1
    assert res.records[0].merchant == "Café Roast"

    cp1252 = tmp_path / "legacy.csv"
    cp1252.write_bytes("bank_id,ref_id,date,status,amount\nB1,REF-1,2026-10-01,SETTLED,100.00\n".encode("cp1252"))
    bres = parse_bank_file(cp1252, institution="generic_bank")
    assert len(bres.records) == 1

    btxt = parse_bank_text('[{"bank_id":"B2","ref_id":"REF-2","date":"2026-10-01","status":"SETTLED","amount":50}]', file_format="json", institution="generic_bank")
    assert len(btxt.records) == 1


def test_registry_errors_and_detection() -> None:
    assert len(list_parsers()) >= 10
    inst, kind, conf, matched = detect_institution(["narration", "chq_ref_no", "value_dt", "withdrawal_amt", "deposit_amt"])
    assert inst == "hdfc" and kind == "bank" and conf == 1.0 and len(matched) == 5
    inst2, _, conf2, _ = detect_institution(["foo", "bar"], kind="bank")
    assert inst2 == "generic_bank" and conf2 == 0.0
    with pytest.raises(UnsupportedInstitutionError):
        get_parser("unknown_bank")
