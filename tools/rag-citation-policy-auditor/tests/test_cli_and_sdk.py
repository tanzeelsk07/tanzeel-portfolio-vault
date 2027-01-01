"""Tests covering CLI (legacy + v3 subcommands) and sync/async httpx SDK clients."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest

from rag_auditor.api.app import create_app
from rag_auditor.cli import main as cli_main
from rag_auditor.config import Settings
from rag_auditor.exceptions import SdkApiError
from rag_auditor.schemas import AuditRequest, BatchAuditRequest
from rag_auditor.sdk import AsyncAuditorClient, AuditorClient


class TestCliAndSdk:
    def test_cli_legacy_and_subcommands(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        db = tmp_path / "cli_audit.db"
        monkeypatch.setenv("SQLITE_PATH", str(db))
        from rag_auditor.config import get_settings

        get_settings.cache_clear()

        src = tmp_path / "src.txt"
        ans = tmp_path / "ans.txt"
        src.write_text("Clause 4.2: Refunds up to ₹5,000 are reviewed after inspection.", encoding="utf-8")
        ans.write_text("Refunds up to ₹5,000 are reviewed after inspection.", encoding="utf-8")

        # Legacy flags
        assert cli_main(["--source", str(src), "--answer", str(ans), "--format", "json"]) == 0
        assert json.loads(capsys.readouterr().out)["summary"]["grounded_pct"] == 100.0
        assert cli_main(["--source", str(src), "--answer", str(ans), "--format", "md"]) == 0
        assert "100.0% Grounded" in capsys.readouterr().out

        # Subcommands
        assert cli_main(["audit", "--source", str(src), "--answer", str(ans), "--persist", "--format", "json"]) == 0
        assert json.loads(capsys.readouterr().out)["summary"]["compliance_status"] == "PASS"
        assert cli_main(["audit", "--source", str(src), "--answer", str(ans), "--format", "html"]) == 0
        assert "<!doctype html>" in capsys.readouterr().out
        assert cli_main(["audit", "--source", str(src), "--answer", str(ans), "--format", "md"]) == 0
        assert "RAG Citation" in capsys.readouterr().out

        assert cli_main(["policies"]) == 0
        assert len(json.loads(capsys.readouterr().out)) == 3
        assert cli_main(["policies", "--pack-id", "commercial_saas_legal"]) == 0
        assert json.loads(capsys.readouterr().out)["pack_id"] == "commercial_saas_legal"

        assert cli_main(["history", "--limit", "5"]) == 0
        assert len(json.loads(capsys.readouterr().out)) == 1
        assert cli_main(["trends", "--days", "7"]) == 0
        assert json.loads(capsys.readouterr().out)

        oa = tmp_path / "openapi.json"
        assert cli_main(["openapi", "--output", str(oa)]) == 0
        assert json.loads(oa.read_text(encoding="utf-8"))["openapi"].startswith("3.1")
        get_settings.cache_clear()

    def test_sync_and_async_sdk(self, tmp_settings: Settings) -> None:
        app = create_app(tmp_settings)
        req = AuditRequest(
            source_text="Clause 4.2: Refunds are reviewed after inspection.",
            answer_text="Refunds are reviewed after inspection.",
            policy_packs=["enterprise_ai_grounding"],
        )

        def _mock(request: httpx.Request) -> httpx.Response:
            p = request.url.path
            if p == "/health":
                return httpx.Response(200, json={"status": "ok", "service": "rag-citation-policy-auditor", "version": "3.0.0", "checks": {}})
            if p == "/metrics":
                return httpx.Response(200, text="auditor_runs_total 1\n")
            if p == "/v1/policies":
                return httpx.Response(200, json=[{"pack_id": "enterprise_ai_grounding"}])
            if p == "/v1/history":
                return httpx.Response(200, json=[])
            if p == "/v1/trends":
                return httpx.Response(200, json=[])
            return httpx.Response(404, json={"detail": "Not found"})

        with (
            AuditorClient(transport=httpx.MockTransport(_mock)) as sc,
        ):
            assert sc.health().status == "ok"
            assert "auditor_runs_total" in sc.metrics()
            assert sc.list_policies()[0]["pack_id"] == "enterprise_ai_grounding"
            assert sc.history(limit=5, language="en") == []
            assert sc.trends(days=7) == []

        with (
            AuditorClient(transport=httpx.MockTransport(lambda _: httpx.Response(404, json={"detail": "missing"}))) as err_c,
            pytest.raises(SdkApiError),
        ):
            err_c.list_policies()

        with (
            AuditorClient(transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"not": "a list"}))) as bad_c,
            pytest.raises(SdkApiError),
        ):
            bad_c.list_policies()

        async def _run() -> None:
            transport = httpx.ASGITransport(app=app)
            async with AsyncAuditorClient(transport=transport) as client:
                assert (await client.health()).status == "ok"
                res = await client.audit(req)
                assert res.summary.compliance_status == "PASS"
                batch = await client.audit_batch(BatchAuditRequest(items=[req]))
                assert batch.total == 1
                assert len(await client.list_policies()) == 3
                assert len(await client.history(limit=5, language="en")) >= 1
                assert len(await client.trends(days=7)) >= 1

            async with (
                AsyncAuditorClient(transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"bad": True}))) as bad_a,
            ):
                with pytest.raises(SdkApiError):
                    await bad_a.list_policies()

        asyncio.run(_run())
