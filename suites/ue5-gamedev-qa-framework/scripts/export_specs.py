"""Export OpenAPI 3.1 spec and standalone Pydantic JSON Schemas."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ue5_qa.api.app import create_app  # noqa: E402
from ue5_qa.schemas import (  # noqa: E402
    FrameSample,
    RegressionReport,
    RegressionRequest,
    RubricGradeReport,
    RubricGradeRequest,
    TelemetryAnalyzeRequest,
    TelemetryReport,
    UefnAuditReport,
    UefnAuditRequest,
)


def main() -> None:
    openapi_dir = ROOT / "openapi"
    schemas_dir = ROOT / "schemas"
    openapi_dir.mkdir(parents=True, exist_ok=True)
    schemas_dir.mkdir(parents=True, exist_ok=True)

    app = create_app()
    spec = app.openapi()
    (openapi_dir / "openapi.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    models = {
        "frame_sample": FrameSample,
        "telemetry_analyze_request": TelemetryAnalyzeRequest,
        "telemetry_report": TelemetryReport,
        "regression_request": RegressionRequest,
        "regression_report": RegressionReport,
        "uefn_audit_request": UefnAuditRequest,
        "uefn_audit_report": UefnAuditReport,
        "rubric_grade_request": RubricGradeRequest,
        "rubric_grade_report": RubricGradeReport,
    }
    for name, model in models.items():
        target = schemas_dir / f"{name}.json"
        target.write_text(json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8")

    print(f"Exported openapi/openapi.json and {len(models)} JSON schemas.")


if __name__ == "__main__":
    main()
