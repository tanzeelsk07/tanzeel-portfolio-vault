"""Integration tests covering FastAPI routes, SDK clients, Prometheus metrics, and CLI."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from ue5_qa.api.app import create_app
from ue5_qa.cli import main as cli_main
from ue5_qa.config import Settings
from ue5_qa.generator import generate_frames
from ue5_qa.logging_config import JsonLogFormatter
from ue5_qa.metrics import MetricsRegistry
from ue5_qa.schemas import (
    RegressionRequest,
    RubricGradeRequest,
    TelemetryAnalyzeRequest,
    UefnAuditRequest,
)
from ue5_qa.sdk.client import AsyncUe5QaClient, Ue5QaClient

ROOT = Path(__file__).resolve().parent.parent


def test_api_endpoints_and_metrics(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert "X-Request-ID" in health.headers

    assert client.get("/").status_code == 200

    base = [f.model_dump() for f in generate_frames(40, scenario="balanced", seed=1)]
    cand = [f.model_dump() for f in generate_frames(40, scenario="regressed_candidate", seed=2)]

    tel = client.post("/v1/telemetry/analyze", json={"build_id": "t1", "frames": base})
    assert tel.status_code == 200
    assert tel.json()["frame_count"] == 40

    reg = client.post(
        "/v1/regression/compare",
        json={"baseline_build_id": "b", "candidate_build_id": "c", "baseline_frames": base, "candidate_frames": cand},
    )
    assert reg.status_code == 200
    assert reg.json()["gate"] == "FAIL"

    uefn = client.post("/v1/uefn/audit", json={"tiers": {"meshes": 30000}})
    assert uefn.status_code == 200
    assert uefn.json()["gate"] == "PASS"

    bad_uefn = client.post("/v1/uefn/audit", json={"tiers": {}})
    assert bad_uefn.status_code == 422

    rules = client.get("/v1/rubric/rules?language=cpp")
    assert rules.status_code == 200
    assert len(rules.json()) == 5

    grade = client.post(
        "/v1/rubric/grade",
        json={"language": "verse", "code": "loop:\n    set X += 1\n", "filename": "bad.verse"},
    )
    assert grade.status_code == 200
    assert grade.json()["verdict"] == "REJECT"

    metrics_text = client.get("/metrics").text
    assert "ue5_qa_frames_analyzed_total" in metrics_text
    assert "ue5_qa_regressions_failed_total 1" in metrics_text


def test_metrics_and_json_formatter_direct() -> None:
    reg = MetricsRegistry()
    reg.record_request("GET", "/boom", 500, 12.5)
    reg.record_frames(10)
    reg.record_rubric_scan()
    reg.record_regression_result("FAIL")
    reg.record_regression_result("PASS")
    rendered = reg.render_prometheus()
    assert 'status="500"' in rendered
    assert "ue5_qa_regressions_failed_total 1" in rendered

    fmt = JsonLogFormatter()
    rec = logging.LogRecord("test", logging.ERROR, "x.py", 1, "boom", (), None)
    rec.request_id = "abc123"
    parsed = json.loads(fmt.format(rec))
    assert parsed["request_id"] == "abc123"


def test_sync_sdk_with_asgi_transport() -> None:
    app = create_app(Settings(log_level="WARNING", log_format="json"))
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json=TestClient(app).request(req.method, str(req.url), content=req.content, headers=req.headers).json()))
    client = Ue5QaClient(base_url="http://testserver")
    client._client = httpx.Client(base_url="http://testserver", transport=transport)
    try:
        assert client.health().status == "ok"
        frames = generate_frames(20, scenario="balanced", seed=4)
        assert client.analyze_telemetry(TelemetryAnalyzeRequest(frames=frames)).frame_count == 20
        assert client.compare_regression(RegressionRequest(baseline_frames=frames, candidate_frames=frames)).gate == "PASS"
        assert client.audit_uefn(UefnAuditRequest(tiers={"meshes": 1000})).gate == "PASS"
        assert client.grade_rubric(RubricGradeRequest(language="cpp", code="int x = 0;")).verdict == "PASS"
        assert len(client.list_rules("verse")) == 3
    finally:
        client.close()


@pytest.mark.anyio
async def test_async_sdk_with_asgi_transport() -> None:
    app = create_app(Settings(log_level="WARNING", log_format="text"))
    aclient = AsyncUe5QaClient(base_url="http://testserver")
    aclient._client = httpx.AsyncClient(base_url="http://testserver", transport=httpx.ASGITransport(app=app))
    try:
        assert (await aclient.health()).status == "ok"
        frames = generate_frames(20, scenario="balanced", seed=5)
        assert (await aclient.analyze_telemetry(TelemetryAnalyzeRequest(frames=frames))).frame_count == 20
        assert (await aclient.compare_regression(RegressionRequest(baseline_frames=frames, candidate_frames=frames))).gate == "PASS"
        assert (await aclient.audit_uefn(UefnAuditRequest(tiers={"meshes": 1000}))).gate == "PASS"
        assert (await aclient.grade_rubric(RubricGradeRequest(language="cpp", code="int x = 0;"))).verdict == "PASS"
    finally:
        await aclient.aclose()


def test_cli_subcommands(capsys: pytest.CaptureFixture[str]) -> None:
    base_csv = ROOT / "data" / "baseline_trace.csv"
    cand_csv = ROOT / "data" / "candidate_trace.csv"
    hitch_json = ROOT / "data" / "hitchy_trace.json"
    uefn_json = ROOT / "data" / "uefn_island_sample.json"
    ref_verse = ROOT / "uefn_verse" / "round_manager_device.verse"

    assert cli_main(["analyze-trace", str(base_csv)]) == 0
    assert json.loads(capsys.readouterr().out)["frame_count"] > 0

    assert cli_main(["analyze-trace", str(hitch_json)]) == 0
    assert json.loads(capsys.readouterr().out)["hitch_count"] > 0

    assert cli_main(["compare", str(base_csv), str(cand_csv)]) == 2
    assert json.loads(capsys.readouterr().out)["gate"] == "FAIL"

    assert cli_main(["audit-uefn", str(uefn_json)]) == 0
    assert json.loads(capsys.readouterr().out)["gate"] == "WARN"

    assert cli_main(["grade", str(ref_verse)]) == 0
    assert json.loads(capsys.readouterr().out)["verdict"] == "PASS"
