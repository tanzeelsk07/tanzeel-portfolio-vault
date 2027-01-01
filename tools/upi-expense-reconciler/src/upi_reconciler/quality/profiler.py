"""Automated data-quality profiler for UPI and bank statement ingestions."""

from __future__ import annotations

import math
import statistics
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any

from ..models import BankSettlement, UpiTransaction
from ..parsers.base import IST, ParseResult
from ..schemas import ColumnQualityStat, OutlierRecord, QualityScorecardSchema


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = (pct / 100.0) * (len(sorted_vals) - 1)
    low = int(math.floor(rank))
    high = min(len(sorted_vals) - 1, low + 1)
    frac = rank - low
    return sorted_vals[low] + (sorted_vals[high] - sorted_vals[low]) * frac


def _shannon_entropy(values: list[str]) -> float:
    if not values:
        return 0.0
    counts = Counter(values)
    total = len(values)
    ent = 0.0
    for count in counts.values():
        p = count / total
        if p > 0:
            ent -= p * math.log2(p)
    return round(ent, 4)


def _grade(score: float) -> str:
    if score >= 95:
        return "A+"
    if score >= 88:
        return "A"
    if score >= 78:
        return "B"
    if score >= 65:
        return "C"
    if score >= 50:
        return "D"
    return "F"


def profile_parse_result(
    result: ParseResult[Any],
    *,
    reference_now: datetime | None = None,
    outlier_z_threshold: float = 3.5,
) -> QualityScorecardSchema:
    """Profile a parsed batch for schema drift, nulls, duplicate UTRs, and outliers."""
    now_ist = (reference_now or datetime.now(UTC).astimezone(IST).replace(tzinfo=None)) + timedelta(hours=24)
    records = result.records
    total_rows = result.total_rows

    # Column null rates & cardinality from raw rows
    col_stats: list[ColumnQualityStat] = []
    if result.raw_rows:
        n_raw = len(result.raw_rows)
        for col in result.observed_columns:
            nulls = sum(1 for r in result.raw_rows if not r.get(col, "").strip())
            uniques = len({r.get(col, "").strip() for r in result.raw_rows if r.get(col, "").strip()})
            col_stats.append(
                ColumnQualityStat(
                    column=col,
                    null_count=nulls,
                    null_rate=round(nulls / n_raw, 4),
                    unique_count=uniques,
                )
            )

    # Duplicate ref_id/UTR detection
    ref_counts = Counter(r.ref_id for r in records if r.ref_id)
    dup_refs = sorted(ref for ref, c in ref_counts.items() if c > 1)

    # Timestamp checks
    future_count = sum(1 for r in records if r.tx_date > now_ist)
    non_monotonic = 0
    for prev, curr in zip(records, records[1:], strict=False):
        if curr.tx_date < prev.tx_date:
            non_monotonic += 1

    # Amount distribution & outliers (IQR + modified z-score)
    amounts = sorted(float(r.amount) for r in records)
    if amounts:
        amt_min = round(amounts[0], 2)
        amt_max = round(amounts[-1], 2)
        amt_med = round(_percentile(amounts, 50.0), 2)
        q1 = _percentile(amounts, 25.0)
        q3 = _percentile(amounts, 75.0)
        iqr = round(max(0.0, q3 - q1), 2)
        p95 = round(_percentile(amounts, 95.0), 2)
        abs_devs = [abs(a - amt_med) for a in amounts]
        mad = statistics.median(abs_devs)
        upper_iqr = q3 + 1.5 * iqr if iqr > 0 else float("inf")
        outliers: list[OutlierRecord] = []
        for r in records:
            mod_z = (0.6745 * (r.amount - amt_med) / mad) if mad > 0 else 0.0
            is_iqr = iqr > 0 and r.amount > upper_iqr
            if abs(mod_z) >= outlier_z_threshold or is_iqr:
                tx_id = r.tx_id if isinstance(r, UpiTransaction) else r.bank_id
                method = "modified_z+iqr" if (abs(mod_z) >= outlier_z_threshold and is_iqr) else ("modified_z" if abs(mod_z) >= outlier_z_threshold else "iqr_fence")
                outliers.append(
                    OutlierRecord(
                        tx_id=tx_id,
                        ref_id=r.ref_id,
                        amount=round(r.amount, 2),
                        z_score=round(mod_z, 3),
                        method=method,
                    )
                )
        outliers.sort(key=lambda o: abs(o.z_score), reverse=True)
    else:
        amt_min = amt_max = amt_med = p95 = iqr = 0.0
        outliers = []

    merchants = [
        (r.merchant if isinstance(r, UpiTransaction) else (r.merchant_hint or r.narration))
        for r in records
    ]
    entropy = _shannon_entropy([m.lower() for m in merchants if m])

    schema_drift = bool(result.missing_columns or result.extra_columns)

    # Weighted scorecard 0..100
    score = 100.0
    if total_rows > 0:
        quarantine_ratio = len(result.quarantined) / total_rows
        score -= min(35.0, quarantine_ratio * 120.0)
        dup_ratio = len(dup_refs) / max(1, len(records))
        score -= min(20.0, dup_ratio * 100.0)
        future_ratio = future_count / max(1, len(records))
        score -= min(10.0, future_ratio * 50.0)
    if result.missing_columns:
        score -= min(20.0, len(result.missing_columns) * 5.0)
    if result.extra_columns:
        score -= min(5.0, len(result.extra_columns) * 1.0)
    if col_stats:
        avg_null = sum(c.null_rate for c in col_stats) / len(col_stats)
        score -= min(15.0, avg_null * 40.0)
    score = round(max(0.0, min(100.0, score)), 2)

    return QualityScorecardSchema(
        institution=result.institution,
        total_rows=total_rows,
        valid_rows=len(records),
        quarantined_rows=len(result.quarantined),
        expected_columns=result.expected_columns,
        observed_columns=result.observed_columns,
        missing_columns=result.missing_columns,
        extra_columns=result.extra_columns,
        schema_drift_detected=schema_drift,
        duplicate_ref_count=len(dup_refs),
        duplicate_refs_sample=dup_refs[:15],
        future_timestamp_count=future_count,
        non_monotonic_timestamp_count=non_monotonic,
        amount_min=amt_min,
        amount_median=amt_med,
        amount_p95=p95,
        amount_max=amt_max,
        amount_iqr=iqr,
        outlier_count=len(outliers),
        outliers_sample=outliers[:15],
        merchant_entropy_bits=entropy,
        column_stats=col_stats,
        score=score,
        grade=_grade(score),
    )


def scorecard_to_markdown(card: QualityScorecardSchema) -> str:
    lines = [
        f"# Data Quality Scorecard — `{card.institution}`",
        "",
        f"- **Score:** **{card.score:.2f} / 100** (Grade `{card.grade}`)",
        f"- **Rows:** {card.valid_rows:,} valid / {card.quarantined_rows:,} quarantined ({card.total_rows:,} total)",
        f"- **Schema Drift:** {'YES' if card.schema_drift_detected else 'NO'}",
        f"- **Duplicate UTR/Ref IDs:** {card.duplicate_ref_count:,}",
        f"- **Outliers (IQR / Modified Z):** {card.outlier_count:,}",
        f"- **Amount Distribution (INR):** min ₹{card.amount_min:,.2f} · median ₹{card.amount_median:,.2f} · p95 ₹{card.amount_p95:,.2f} · max ₹{card.amount_max:,.2f}",
        f"- **Merchant Entropy:** {card.merchant_entropy_bits:.3f} bits",
        "",
        "## Column Null-Rate Profile",
        "| Column | Nulls | Null Rate | Unique Values |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for stat in card.column_stats:
        lines.append(f"| `{stat.column}` | {stat.null_count} | {stat.null_rate * 100:.1f}% | {stat.unique_count} |")
    return "\n".join(lines) + "\n"


def profile_records(
    records: list[UpiTransaction] | list[BankSettlement],
    *,
    institution: str = "generic_upi",
) -> QualityScorecardSchema:
    kind = "bank" if records and isinstance(records[0], BankSettlement) else "upi"
    pr: ParseResult[Any] = ParseResult(institution=institution, kind=kind, records=list(records))
    return profile_parse_result(pr)
