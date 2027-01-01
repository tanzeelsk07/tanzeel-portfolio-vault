"""Integration tests for FastAPI routes, sync/async SDK, CLI, and structured logging."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from ecom_ops.api.app import create_app
from ecom_ops.cli import main
from ecom_ops.config import Settings
from ecom_ops.exceptions import SdkApiError
from ecom_ops.logging_config import JsonFormatter, configure_logging
from ecom_ops.schemas import (
    AbTestRequest,
    AttributionRequest,
    CopyAuditRequest,
    JourneyInput,
    RefundCaseRequest,
    SlaTicketInput,
    TouchpointInput,
    TriageRequest,
    UnitEconomicsRequest,
)
from ecom_ops.sdk import AsyncEcomOpsClient, EcomOpsClient

ROOT = Path(__file__).resolve().parents[1]


def test_api_routes_end_to_end(api_client: TestClient) -> None:
    h = api_client.get("/health", headers={"X-Request-ID": "req-7"})
    assert h.status_code == 200 and h.headers["X-Request-ID"] == "req-7"
    assert api_client.get("/").status_code == 200
    assert "E-Commerce Ops" in api_client.get("/").text
    assert api_client.get("/v1/policies").status_code == 200

    assert api_client.post("/v1/support/triage", json={"body": "refund pending"}).status_code == 200
    assert api_client.post("/v1/support/sla", json={"ticket_id": "t1", "age_hours": 10.0}).status_code == 200
    assert api_client.post("/v1/support/refund-check", json={"reason": "defective", "days_since_delivery": 5, "days_since_refund_request": 4}).status_code == 200
    assert api_client.post("/v1/marketing/compliance", json={"text": "Clean offer"}).status_code == 200
    assert api_client.post("/v1/marketing/attribution", json={"journeys": [{"journey_id": "j1", "conversion_revenue_inr": 500, "touchpoints": [{"channel": "upi", "days_before_conversion": 1}]}]}).status_code == 200
    assert api_client.post("/v1/marketing/ab-test", json={"control_visitors": 1000, "control_conversions": 50, "treatment_visitors": 1000, "treatment_conversions": 65}).status_code == 200
    assert api_client.post("/v1/marketing/unit-economics", json={"gross_revenue_inr": 50000}).status_code == 200
    assert api_client.get("/v1/warehouse/analytics/unit_economics").status_code == 200
    assert api_client.get("/metrics").status_code == 200

    bad = api_client.post("/v1/marketing/ab-test", json={"control_visitors": 10, "control_conversions": 15, "treatment_visitors": 10, "treatment_conversions": 5})
    assert bad.status_code == 400 and bad.json()["error_code"] == "INVALID_INPUT"

    big = api_client.post("/v1/support/triage", content=b"{}", headers={"Content-Length": str(10 * 1024 * 1024)})
    assert big.status_code == 413


def test_sdk_cli_and_logging(api_client: TestClient, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        r = api_client.request(req.method, str(req.url.path), content=req.content, headers=dict(req.headers))
        return httpx.Response(r.status_code, json=r.json())

    with EcomOpsClient(client=httpx.Client(base_url="http://testserver", transport=httpx.MockTransport(handler))) as cli:
        assert cli.health().status == "ok"
        assert cli.triage(TriageRequest(body="refund pending")).queue == "fintech_reconciliation"
        assert cli.predict_sla(SlaTicketInput(ticket_id="s1", age_hours=5.0)).sla_target_hours == 24.0
        assert cli.refund_check(RefundCaseRequest(reason="defective", days_since_delivery=2, days_since_refund_request=2)).eligible_for_refund
        assert cli.audit_copy(CopyAuditRequest(text="Fair offer")).compliant
        assert cli.attribute(AttributionRequest(journeys=[JourneyInput(journey_id="j1", conversion_revenue_inr=100, touchpoints=[TouchpointInput(channel="upi", days_before_conversion=0.5)])])).attributed_sum_inr == 100
        assert cli.ab_test(AbTestRequest(control_visitors=500, control_conversions=25, treatment_visitors=500, treatment_conversions=30)).control_rate == 0.05
        assert cli.unit_economics(UnitEconomicsRequest(gross_revenue_inr=1000)).net_revenue_inr == 1000
        with pytest.raises(SdkApiError):
            cli.ab_test(AbTestRequest(control_visitors=10, control_conversions=12, treatment_visitors=10, treatment_conversions=2))

    async def run_async() -> None:
        app = create_app(Settings(db_path=tmp_path / "async.db", policies_dir=ROOT / "policies", sql_dir=ROOT / "sql"))
        async with AsyncEcomOpsClient(client=httpx.AsyncClient(base_url="http://testserver", transport=httpx.ASGITransport(app=app))) as acli:
            assert (await acli.health()).status == "ok"
            assert (await acli.ab_test(AbTestRequest(control_visitors=200, control_conversions=10, treatment_visitors=200, treatment_conversions=12))).control_rate == 0.05
            assert (await acli.unit_economics(UnitEconomicsRequest(gross_revenue_inr=500))).net_revenue_inr == 500

    asyncio.run(run_async())

    rf = tmp_path / "rf.json"
    rf.write_text(json.dumps({"reason": "defective", "days_since_delivery": 2, "days_since_refund_request": 2}), encoding="utf-8")
    at = tmp_path / "at.json"
    at.write_text(json.dumps({"journeys": [{"journey_id": "j1", "conversion_revenue_inr": 200, "touchpoints": [{"channel": "upi", "days_before_conversion": 1}]}]}), encoding="utf-8")
    oa = tmp_path / "oa.json"

    assert main(["triage", "--body", "delayed shipment"]) == 0
    assert main(["refund-check", "--file", str(rf)]) == 0
    assert main(["compliance", "--text", "Clean ad"]) == 0
    assert main(["attribute", "--file", str(at)]) == 0
    assert main(["ab-test", "--c-vis", "500", "--c-conv", "25", "--t-vis", "500", "--t-conv", "35"]) == 0
    assert main(["unit-economics", "--gross", "10000", "--cogs", "4000"]) == 0
    assert main(["openapi", "--out", str(oa)]) == 0 and oa.is_file()
    capsys.readouterr()

    configure_logging(level="INFO", fmt="json", service_name="s2")
    configure_logging(level="DEBUG", fmt="text", service_name="s2")
    rec = logging.LogRecord("ecom_ops.t", logging.INFO, __file__, 1, "evt", (), None)
    rec.route = "/health"  # type: ignore[attr-defined]
    parsed: dict[str, Any] = json.loads(JsonFormatter().format(rec))
    assert parsed["event"] == "evt" and parsed["route"] == "/health"
