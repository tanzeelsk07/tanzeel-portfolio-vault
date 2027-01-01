#!/usr/bin/env python3
"""Export OpenAPI 3.1 specification and Pydantic v2 JSON Schemas."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from token_studio.api.app import create_app  # noqa: E402
from token_studio.schemas import (  # noqa: E402
    CvdAuditRequest,
    CvdAuditResponse,
    ExportRequest,
    ExportResponse,
    HealthResponse,
    PaletteAuditRequest,
    PaletteAuditResponse,
    RemediationRequest,
    RemediationResult,
    UxAuditRequest,
    UxAuditResponse,
)

MODELS = {
    "palette_audit_request": PaletteAuditRequest,
    "palette_audit_response": PaletteAuditResponse,
    "remediation_request": RemediationRequest,
    "remediation_result": RemediationResult,
    "cvd_audit_request": CvdAuditRequest,
    "cvd_audit_response": CvdAuditResponse,
    "export_request": ExportRequest,
    "export_response": ExportResponse,
    "ux_audit_request": UxAuditRequest,
    "ux_audit_response": UxAuditResponse,
    "health_response": HealthResponse,
}


def main() -> int:
    openapi_dir = ROOT / "openapi"
    schemas_dir = ROOT / "schemas"
    openapi_dir.mkdir(parents=True, exist_ok=True)
    schemas_dir.mkdir(parents=True, exist_ok=True)

    app = create_app()
    spec = app.openapi()
    (openapi_dir / "openapi.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    for name, cls in MODELS.items():
        (schemas_dir / f"{name}.schema.json").write_text(
            json.dumps(cls.model_json_schema(), indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"Exported openapi/openapi.json and {len(MODELS)} schemas to {schemas_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
