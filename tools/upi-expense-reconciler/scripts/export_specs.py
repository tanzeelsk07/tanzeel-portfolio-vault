#!/usr/bin/env python3
"""Export OpenAPI 3.1 schema and Pydantic v2 JSON Schemas from live code."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from upi_reconciler.api.app import create_app  # noqa: E402
from upi_reconciler.config import Settings  # noqa: E402
from upi_reconciler.schemas import (  # noqa: E402
    FindingSchema,
    NormalizedBankRecord,
    NormalizedUpiRecord,
    QualityScorecardSchema,
    ReconciliationBatchRequest,
    ReconciliationReportSchema,
)


def main() -> int:
    openapi_dir = ROOT / "openapi"
    schemas_dir = ROOT / "schemas"
    openapi_dir.mkdir(parents=True, exist_ok=True)
    schemas_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        cfg = Settings(artifacts_dir=Path(td), ledger_db_path=Path(td) / "spec.sqlite3")
        app = create_app(cfg)
        spec = app.openapi()
        (openapi_dir / "openapi.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    models = {
        "upi_record.schema.json": NormalizedUpiRecord,
        "bank_record.schema.json": NormalizedBankRecord,
        "finding.schema.json": FindingSchema,
        "quality_scorecard.schema.json": QualityScorecardSchema,
        "reconciliation_batch_request.schema.json": ReconciliationBatchRequest,
        "reconciliation_report.schema.json": ReconciliationReportSchema,
    }
    for fname, model in models.items():
        (schemas_dir / fname).write_text(json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8")

    print(f"Exported openapi/openapi.json and {len(models)} JSON schemas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
