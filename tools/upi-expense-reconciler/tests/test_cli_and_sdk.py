"""Tests for CLI subcommands and sync/async typed Python SDK clients."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from upi_reconciler.cli import main as cli_main
from upi_reconciler.exceptions import SdkApiError
from upi_reconciler.schemas import (
    NormalizedBankRecord,
    NormalizedUpiRecord,
    ReconciliationBatchRequest,
)
from upi_reconciler.sdk import AsyncReconcilerClient, ReconcilerClient


def test_cli_subcommands(tmp_path: Path, data_dir: Path, capsys: pytest.CaptureFixture[str]) -> None:
    db = tmp_path / "cli.sqlite3"
    rc = cli_main(["reconcile", "--upi", str(data_dir / "sample_upi.csv"), "--bank", str(data_dir / "sample_bank.csv"), "--db", str(db), "--format", "csv"])
    assert rc == 0
    assert "DUPLICATE_DEBIT" in capsys.readouterr().out

    assert cli_main(["profile", "--file", str(data_dir / "hdfc_sample.csv"), "--kind", "bank", "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["institution"] == "hdfc"

    assert cli_main(["benchmark", "--rows", "200", "--seed", "7"]) == 0
    bench = json.loads(capsys.readouterr().out)
    assert bench["evaluation"]["f1"] >= 0.90

    assert cli_main(["analytics", "--query", "cashflow", "--db", str(db)]) == 0
    assert len(json.loads(capsys.readouterr().out)) >= 2

    spec_out = tmp_path / "openapi.json"
    assert cli_main(["openapi", "--out", str(spec_out)]) == 0
    assert json.loads(spec_out.read_text(encoding="utf-8"))["openapi"].startswith("3.")


def test_sync_and_async_sdk_clients(api_client: TestClient) -> None:
    now = datetime(2026, 10, 12, 12, 0)
    req = ReconciliationBatchRequest(
        batch_label="sdk-batch",
        upi_rows=[NormalizedUpiRecord(tx_id="S1", ref_id="SR1", tx_date=now, merchant="Cafe", amount=150.0)],
        bank_rows=[NormalizedBankRecord(bank_id="SB1", ref_id="SR1", tx_date=now, status="SETTLED", amount=150.0)],
    )

    def sync_handler(request: httpx.Request) -> httpx.Response:
        r = api_client.request(request.method, request.url.path, params=dict(request.url.params), content=request.content, headers={"content-type": request.headers.get("content-type", "application/json")})
        return httpx.Response(r.status_code, content=r.content, headers=dict(r.headers))

    with ReconcilerClient("http://testserver", transport=httpx.MockTransport(sync_handler)) as sdk:
        assert sdk.health().status == "ok"
        assert len(sdk.list_parsers()) >= 10
        assert sdk.detect_parser(["chq_ref_no", "narration", "value_dt", "withdrawal_amt", "deposit_amt"]).detected_institution == "hdfc"
        rep = sdk.reconcile_batch(req)
        assert rep.summary.clean_matches == 1
        assert len(sdk.list_batches()) == 1
        assert sdk.get_batch(rep.batch_id)["batch_id"] == rep.batch_id
        assert sdk.list_anomalies(batch_id=rep.batch_id)["total"] == 0
        assert sdk.profile_text(institution="generic_upi", content="tx_id,ref_id,date,merchant,amount\nU1,R1,2026-10-01,Cafe,99\n").valid_rows == 1
        assert "UPI Reconciliation Report" in sdk.export_report(rep.batch_id, fmt="html")
        with pytest.raises(SdkApiError):
            sdk.get_batch("missing-batch")

    async def run_async() -> None:
        async def async_handler(request: httpx.Request) -> httpx.Response:
            return sync_handler(request)

        async with AsyncReconcilerClient("http://testserver", transport=httpx.MockTransport(async_handler)) as asdk:
            assert (await asdk.health()).status == "ok"
            assert (await asdk.reconcile_batch(req)).summary.clean_matches == 1
            assert isinstance(await asdk.analytics_cashflow(), list)

    asyncio.run(run_async())
