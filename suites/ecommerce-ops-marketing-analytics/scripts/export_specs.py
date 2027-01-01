#!/usr/bin/env python3
"""Export OpenAPI 3.1 schema and Pydantic v2 JSON Schemas."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ecom_ops.api.app import create_app  # noqa: E402
from ecom_ops.config import Settings  # noqa: E402
from ecom_ops.schemas import (  # noqa: E402
    AbTestRequest,
    AbTestResponse,
    AttributionRequest,
    AttributionResponse,
    CopyAuditRequest,
    CopyAuditResponse,
    HealthResponse,
    RefundCaseRequest,
    RefundCaseResponse,
    SlaPrediction,
    SlaTicketInput,
    TriageRequest,
    TriageResponse,
    UnitEconomicsRequest,
    UnitEconomicsResponse,
)

MODELS = {
    "triage_request": TriageRequest,
    "triage_response": TriageResponse,
    "sla_ticket_input": SlaTicketInput,
    "sla_prediction": SlaPrediction,
    "refund_case_request": RefundCaseRequest,
    "refund_case_response": RefundCaseResponse,
    "copy_audit_request": CopyAuditRequest,
    "copy_audit_response": CopyAuditResponse,
    "attribution_request": AttributionRequest,
    "attribution_response": AttributionResponse,
    "ab_test_request": AbTestRequest,
    "ab_test_response": AbTestResponse,
    "unit_economics_request": UnitEconomicsRequest,
    "unit_economics_response": UnitEconomicsResponse,
    "health_response": HealthResponse,
}


def main() -> int:
    openapi_dir = ROOT / "openapi"
    schemas_dir = ROOT / "schemas"
    openapi_dir.mkdir(parents=True, exist_ok=True)
    schemas_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        app = create_app(Settings(db_path=Path(tmp) / "spec.db"))
        (openapi_dir / "openapi.json").write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")

    for name, cls in MODELS.items():
        (schemas_dir / f"{name}.schema.json").write_text(
            json.dumps(cls.model_json_schema(), indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"Exported openapi/openapi.json and {len(MODELS)} schemas to {schemas_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
