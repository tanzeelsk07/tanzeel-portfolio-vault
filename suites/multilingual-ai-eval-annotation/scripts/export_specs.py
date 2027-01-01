#!/usr/bin/env python3
"""Export OpenAPI 3.1 specification and Pydantic v2 JSON Schemas."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_eval_suite.api.app import create_app  # noqa: E402
from ai_eval_suite.config import Settings  # noqa: E402
from ai_eval_suite.schemas import (  # noqa: E402
    AdjudicationRequest,
    AdjudicationResponse,
    CodeGradeRequest,
    CodeGradeResponse,
    GuardrailRequest,
    GuardrailResponse,
    HealthResponse,
    IaaRequest,
    IaaResponse,
    LeaderboardResponse,
    MultilingualAuditRequest,
    MultilingualAuditResponse,
    PairwiseVoteInput,
    RubricScoreRequest,
    RubricScoreResponse,
    TokenBudgetRequest,
    TokenBudgetResponse,
)

MODELS = {
    "rubric_score_request": RubricScoreRequest,
    "rubric_score_response": RubricScoreResponse,
    "pairwise_vote_input": PairwiseVoteInput,
    "leaderboard_response": LeaderboardResponse,
    "iaa_request": IaaRequest,
    "iaa_response": IaaResponse,
    "adjudication_request": AdjudicationRequest,
    "adjudication_response": AdjudicationResponse,
    "code_grade_request": CodeGradeRequest,
    "code_grade_response": CodeGradeResponse,
    "multilingual_audit_request": MultilingualAuditRequest,
    "multilingual_audit_response": MultilingualAuditResponse,
    "token_budget_request": TokenBudgetRequest,
    "token_budget_response": TokenBudgetResponse,
    "guardrail_request": GuardrailRequest,
    "guardrail_response": GuardrailResponse,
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
