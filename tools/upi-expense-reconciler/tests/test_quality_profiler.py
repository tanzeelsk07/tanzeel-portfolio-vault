"""Tests for the automated data-quality profiler and scorecard rendering."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from upi_reconciler.models import UpiTransaction
from upi_reconciler.parsers import parse_bank_file, parse_upi_text
from upi_reconciler.quality import profile_parse_result, profile_records, scorecard_to_markdown


def test_profile_detects_drift_quarantine_and_nulls(data_dir: Path) -> None:
    res = parse_bank_file(data_dir / "hdfc_sample.csv", institution="hdfc")
    card = profile_parse_result(res, reference_now=datetime(2026, 10, 15))
    assert card.quarantined_rows == 1
    assert card.valid_rows == 2
    assert 0.0 <= card.score < 100.0
    md = scorecard_to_markdown(card)
    assert "Data Quality Scorecard" in md
    assert "Column Null-Rate Profile" in md


def test_profile_detects_duplicates_outliers_and_future_timestamps() -> None:
    base = datetime(2026, 10, 1, 10, 0)
    recs = [
        UpiTransaction(f"T{i}", "DUPREF" if i < 2 else f"REF{i}", base + timedelta(hours=i), f"Shop{i}", "General", "DEBIT", "COMPLETED", 100.0 + i)
        for i in range(12)
    ]
    # Add non-monotonic future outlier
    recs.append(UpiTransaction("T99", "REF99", base + timedelta(days=50), "MegaStore", "Shopping", "DEBIT", "COMPLETED", 99999.0))
    recs.append(UpiTransaction("T100", "REF100", base - timedelta(days=2), "TinyShop", "General", "DEBIT", "COMPLETED", 50.0))
    from upi_reconciler.parsers import ParseResult

    card = profile_parse_result(
        ParseResult(institution="phonepe", kind="upi", records=recs),
        reference_now=datetime(2026, 10, 15),
    )
    assert card.duplicate_ref_count == 1
    assert card.future_timestamp_count == 1
    assert card.non_monotonic_timestamp_count >= 1
    assert card.outlier_count >= 1
    assert card.merchant_entropy_bits > 2.0


def test_profile_empty_and_extra_column_drift() -> None:
    csv_text = "tx_id,ref_id,date,merchant,unexpected_col,amount\nU1,R1,2026-10-01,Cafe,foo,120.00\n"
    res = parse_upi_text(csv_text, institution="generic_upi")
    card = profile_parse_result(res, reference_now=datetime(2026, 10, 5))
    assert card.schema_drift_detected is True
    assert "unexpected_col" in card.extra_columns
    empty_card = profile_records([], institution="generic_upi")
    assert empty_card.total_rows == 0 and empty_card.grade == "A+"
