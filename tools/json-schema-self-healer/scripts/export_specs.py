#!/usr/bin/env python3
"""Export OpenAPI 3.1 specification and Draft 2020-12 JSON Schemas."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from json_healer.api.app import create_app  # noqa: E402
from json_healer.coding_eval import PRESET_SCHEMAS  # noqa: E402
from json_healer.schemas import (  # noqa: E402
    BatchHealRequest,
    BatchHealResponse,
    CodingEvalBatchRequest,
    CodingEvalBatchResponse,
    HealRequest,
    HealResponse,
    ValidateRequest,
    ValidateResponse,
)


def main() -> int:
    openapi_dir = ROOT / "openapi"
    schemas_dir = ROOT / "schemas"
    openapi_dir.mkdir(parents=True, exist_ok=True)
    schemas_dir.mkdir(parents=True, exist_ok=True)

    app = create_app()
    spec = app.openapi()
    (openapi_dir / "openapi.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    for name, preset in PRESET_SCHEMAS.items():
        (schemas_dir / f"preset_{name}.schema.json").write_text(
            json.dumps(preset, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    models = {
        "heal_request": HealRequest,
        "heal_response": HealResponse,
        "batch_heal_request": BatchHealRequest,
        "batch_heal_response": BatchHealResponse,
        "validate_request": ValidateRequest,
        "validate_response": ValidateResponse,
        "coding_eval_request": CodingEvalBatchRequest,
        "coding_eval_response": CodingEvalBatchResponse,
    }
    for name, model in models.items():
        (schemas_dir / f"{name}.schema.json").write_text(
            json.dumps(model.model_json_schema(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    print(f"Exported OpenAPI spec + {len(PRESET_SCHEMAS) + len(models)} JSON Schemas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
