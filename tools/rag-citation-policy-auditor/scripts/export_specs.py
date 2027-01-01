#!/usr/bin/env python3
"""Export OpenAPI 3.1 specification and Pydantic Draft 2020-12 JSON Schemas."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rag_auditor.api.app import create_app  # noqa: E402
from rag_auditor.config import Settings  # noqa: E402
from rag_auditor.schemas import (  # noqa: E402
    AuditHistoryItem,
    AuditRequest,
    AuditResponse,
    BatchAuditRequest,
    BatchAuditResponse,
    ComplianceTrendPoint,
    PolicyPackDef,
    PolicyValidateRequest,
)


def main() -> int:
    openapi_dir = ROOT / "openapi"
    schemas_dir = ROOT / "schemas"
    openapi_dir.mkdir(parents=True, exist_ok=True)
    schemas_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        os.environ.setdefault("LOG_LEVEL", "WARNING")
        cfg = Settings(
            sqlite_path=Path(td) / "spec_tmp.db",
            policies_dir=ROOT / "policies",
            migrations_dir=ROOT / "migrations",
        )
        app = create_app(cfg)
        spec = app.openapi()

    (openapi_dir / "openapi.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    models = {
        "audit_request": AuditRequest,
        "audit_response": AuditResponse,
        "batch_audit_request": BatchAuditRequest,
        "batch_audit_response": BatchAuditResponse,
        "policy_pack": PolicyPackDef,
        "policy_validate_request": PolicyValidateRequest,
        "audit_history_item": AuditHistoryItem,
        "compliance_trend_point": ComplianceTrendPoint,
    }
    for name, model in models.items():
        (schemas_dir / f"{name}.schema.json").write_text(
            json.dumps(model.model_json_schema(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    print(f"Exported OpenAPI 3.1 spec + {len(models)} JSON Schemas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
