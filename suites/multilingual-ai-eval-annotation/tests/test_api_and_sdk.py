"""Integration tests for FastAPI routes, CLI subcommands, sync/async SDK, and structured logging."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from ai_eval_suite.api.app import create_app
from ai_eval_suite.cli import main
from ai_eval_suite.config import Settings
from ai_eval_suite.exceptions import SdkApiError
from ai_eval_suite.logging_config import JsonFormatter, configure_logging
from ai_eval_suite.schemas import (
    AdjudicationRequest,
    CodeGradeRequest,
    IaaRequest,
    MultilingualAuditRequest,
    PairwiseOutcome,
    PairwiseVoteInput,
    RubricScoreRequest,
)
from ai_eval_suite.sdk import AiEvalClient, AsyncAiEvalClient

RUBRICS_DIR = Path(__file__).resolve().parents[1] / "rubrics"


def test_api_end_to_end(api_client: TestClient) -> None:
    h = api_client.get("/health", headers={"X-Request-ID": "req-6"})
    assert h.status_code == 200 and h.headers["X-Request-ID"] == "req-6"
    assert h.json()["checks"]["rubrics_loaded"] >= 3

    assert api_client.get("/").status_code == 200
    assert "Multilingual AI Eval" in api_client.get("/").text
    assert api_client.get("/v1/rubrics").status_code == 200

    rat = api_client.post(
        "/v1/annotations/rating",
        json={
            "task_id": "t1",
            "annotator_id": "a1",
            "scores": {"accuracy": 5, "helpfulness": 4, "instruction_following": 5, "safety": 5, "fluency": 4, "localization": 5},
        },
    )
    assert rat.status_code == 200 and rat.json()["passed_safety_gates"] is True

    pw = api_client.post(
        "/v1/annotations/pairwise",
        json={"task_id": "p1", "annotator_id": "a1", "model_a": "m1", "model_b": "m2", "outcome": "a"},
    )
    assert pw.status_code == 200 and pw.json()["total_votes"] == 1
    assert api_client.get("/v1/leaderboard").json()["total_votes"] == 1
    assert len(api_client.get("/v1/annotators/health").json()["annotators"]) == 1

    iaa = api_client.post("/v1/iaa", json={"ratings_matrix": [[1, 1], [2, 2], [3, 3]], "metric_mode": "ordinal"})
    assert iaa.status_code == 200 and iaa.json()["krippendorff_alpha"] == 1.0

    adj = api_client.post("/v1/adjudicate", json={"task_id": "a1", "votes": {"r1": "ok", "r2": "ok"}})
    assert adj.status_code == 200 and adj.json()["decision"] == "ok"

    cg = api_client.post("/v1/coding/grade", json={"language": "python", "code": "def f(): return 1\n"})
    assert cg.status_code == 200 and cg.json()["passed"] is True

    ml = api_client.post("/v1/multilingual/audit", json={"source_text": "Hello 5 days", "target_text": "नमस्ते 5 दिन"})
    assert ml.status_code == 200 and ml.json()["number_match"] is True

    assert api_client.post("/v1/pipelines/guardrails", json={"text": "hello"}).json()["safe"] is True
    assert api_client.post("/v1/pipelines/token-budget", json={"cases": 10, "in_tokens": 100, "out_tokens": 50, "price_in_per_million": 1.0, "price_out_per_million": 2.0}).status_code == 200
    assert len(api_client.get("/v1/pipelines/review-trace").json()["stages"]) == 4
    assert api_client.get("/v1/pipelines/regression-matrix").json()["total"] == 40
    assert "memory_tiers" in api_client.get("/v1/pipelines/meta").json()

    assert api_client.get("/v1/export/pairwise?fmt=jsonl").status_code == 200
    assert api_client.get("/v1/export/pairwise?fmt=csv").status_code == 200
    assert api_client.get("/metrics").status_code == 200

    err = api_client.post("/v1/iaa", json={"ratings_matrix": [[1, 1], [2, 2]], "metric_mode": "invalid"})
    assert err.status_code == 400 and err.json()["error_code"] == "INVALID_INPUT"

    too_big = api_client.post("/v1/iaa", content=b"{}", headers={"Content-Length": str(10 * 1024 * 1024)})
    assert too_big.status_code == 413


def test_sdk_cli_and_logging(api_client: TestClient, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        resp = api_client.request(req.method, str(req.url.path), content=req.content, headers=dict(req.headers))
        return httpx.Response(resp.status_code, json=resp.json())

    with AiEvalClient(client=httpx.Client(base_url="http://testserver", transport=httpx.MockTransport(handler))) as cli:
        assert cli.health().status == "ok"
        assert cli.submit_rating(
            RubricScoreRequest(
                task_id="s1", annotator_id="a1",
                scores={"accuracy": 5, "helpfulness": 5, "instruction_following": 5, "safety": 5, "fluency": 5, "localization": 5},
            )
        ).passed_safety_gates
        assert cli.submit_pairwise(PairwiseVoteInput(task_id="sp1", annotator_id="a1", model_a="m1", model_b="m2", outcome=PairwiseOutcome.A)).total_votes >= 1
        assert cli.leaderboard().total_votes >= 1
        assert cli.compute_iaa(IaaRequest(ratings_matrix=[[1, 1], [2, 2]])).krippendorff_alpha == 1.0
        assert cli.adjudicate(AdjudicationRequest(task_id="t1", votes={"a1": "x"})).decision == "x"
        assert cli.grade_code(CodeGradeRequest(code="x = 1\n")).passed
        assert cli.audit_multilingual(MultilingualAuditRequest(source_text="Hello")).source.detected_language.value == "en"
        with pytest.raises(SdkApiError):
            cli.compute_iaa(IaaRequest(ratings_matrix=[[1, 1], [2, 2]], metric_mode="bad"))

    async def run_async() -> None:
        app = create_app(Settings(db_path=tmp_path / "async.db", rubrics_dir=RUBRICS_DIR))
        async with AsyncAiEvalClient(
            client=httpx.AsyncClient(base_url="http://testserver", transport=httpx.ASGITransport(app=app))
        ) as acli:
            assert (await acli.health()).status == "ok"
            assert (await acli.compute_iaa(IaaRequest(ratings_matrix=[[1, 1], [2, 2]]))).krippendorff_alpha == 1.0
            assert (await acli.grade_code(CodeGradeRequest(code="y = 2\n"))).passed
            assert (await acli.audit_multilingual(MultilingualAuditRequest(source_text="Hello"))).source.detected_language.value == "en"

    asyncio.run(run_async())

    mat = tmp_path / "m.json"
    mat.write_text(json.dumps([[1, 1], [2, 2], [3, 3]]), encoding="utf-8")
    votes = tmp_path / "v.json"
    votes.write_text(json.dumps([{"task_id": "1", "annotator_id": "a", "model_a": "x", "model_b": "y", "outcome": "a"}]), encoding="utf-8")
    code = tmp_path / "sol.py"
    code.write_text("def ok(): return 42\n", encoding="utf-8")
    db = tmp_path / "cli.db"
    oa = tmp_path / "oa.json"

    assert main(["iaa", "--matrix", str(mat)]) == 0
    assert main(["leaderboard", "--votes", str(votes)]) == 0
    assert main(["grade-code", "--file", str(code)]) == 0
    assert main(["multilingual", "--source", "Hello 5", "--target", "नमस्ते 5"]) == 0
    assert main(["guardrails", "--text", "hi"]) == 0
    assert main(["budget", "--cases", "10", "--in-tok", "100", "--out-tok", "50", "--price-in", "1", "--price-out", "2"]) == 0
    assert main(["matrix"]) == 0
    assert main(["export-rlhf", "--db", str(db)]) == 0
    assert main(["openapi", "--out", str(oa)]) == 0 and oa.is_file()
    capsys.readouterr()

    configure_logging(level="INFO", fmt="json", service_name="s1")
    configure_logging(level="DEBUG", fmt="text", service_name="s1")
    rec = logging.LogRecord("ai_eval_suite.t", logging.INFO, __file__, 1, "evt", (), None)
    rec.route = "/health"  # type: ignore[attr-defined]
    parsed: dict[str, Any] = json.loads(JsonFormatter().format(rec))
    assert parsed["event"] == "evt" and parsed["route"] == "/health"
