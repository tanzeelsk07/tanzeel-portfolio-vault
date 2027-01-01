"""Tests covering CLI legacy flags, v3 subcommands, and sync/async httpx SDK clients."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest

from json_healer.api.app import create_app
from json_healer.cli import main as cli_main
from json_healer.exceptions import SdkApiError
from json_healer.sdk import AsyncHealerClient, HealerClient


class TestCliAndSdk:
    def test_cli_legacy_and_subcommands(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        payload = tmp_path / "broken.txt"
        payload.write_text("```json\n{tool: 'lint', severity: 'HIGH', line: 10, fix: 'Guard ptr',}\n```", encoding="utf-8")
        batch_file = tmp_path / "batch.jsonl"
        batch_file.write_text('{"tool":"lint_a","severity":"LOW","line":1,"fix":"fix1"}\n{tool:"lint_b",severity:"LOW",line:2,fix:"fix2"}\n', encoding="utf-8")
        valid_file = tmp_path / "valid.json"
        valid_file.write_text('{"tool":"lint","severity":"LOW","line":2,"fix":"ok fix"}', encoding="utf-8")
        eval_file = tmp_path / "eval.json"
        eval_file.write_text(
            json.dumps(
                {
                    "samples": [
                        {
                            "sample_id": "E1",
                            "preset": "defect_report",
                            "taxonomy": "markdown_fence",
                            "policy": "permissive",
                            "candidates": [payload.read_text(encoding="utf-8")],
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        oa_file = tmp_path / "openapi.json"
        batch_out = tmp_path / "batch_out.json"

        # Legacy flags
        assert cli_main(["--input", str(payload), "--preset", "defect_report"]) == 0
        out_legacy = json.loads(capsys.readouterr().out)
        assert out_legacy["ok"] is True

        assert cli_main(["--input", str(payload), "--show-diff"]) == 0
        assert "@@" in capsys.readouterr().out

        assert cli_main(["--input", str(batch_file), "--batch-jsonl", "--preset", "defect_report"]) == 0
        assert json.loads(capsys.readouterr().out)["total"] == 2

        # v3 subcommands
        assert cli_main(["heal", str(payload), "--preset", "defect_report", "--patch-only"]) == 0
        assert isinstance(json.loads(capsys.readouterr().out), list)

        assert cli_main(["heal", str(payload), "--preset", "defect_report", "--show-diff"]) == 0
        assert "@@" in capsys.readouterr().out

        assert cli_main(["batch", str(batch_file), "--preset", "defect_report", "--output", str(batch_out)]) == 0
        assert json.loads(batch_out.read_text(encoding="utf-8"))["valid"] == 2

        assert cli_main(["validate", str(valid_file), "--preset", "defect_report"]) == 0
        assert json.loads(capsys.readouterr().out)["valid"] is True

        assert cli_main(["validate", str(valid_file)]) == 2
        capsys.readouterr()

        assert cli_main(["eval", str(eval_file), "--k", "1"]) == 0
        assert json.loads(capsys.readouterr().out)["overall_pass_at_k"]["pass@1"] == 1.0

        assert cli_main(["openapi", "--output", str(oa_file)]) == 0
        assert json.loads(oa_file.read_text(encoding="utf-8"))["openapi"].startswith("3.1")

    def test_sync_and_async_sdk_over_asgi(self) -> None:
        app = create_app()
        def _sync_handler(req: httpx.Request) -> httpx.Response:
            path = req.url.path
            if path == "/health":
                return httpx.Response(200, json={"status": "ok", "service": "json-schema-self-healer", "version": "3.0.0", "checks": {}})
            if path == "/metrics":
                return httpx.Response(200, text="healer_outcomes_total 1\n")
            if path == "/v1/presets":
                return httpx.Response(200, json={"defect_report": {"type": "object"}})
            if path == "/v1/heal":
                return httpx.Response(
                    200,
                    json={
                        "ok": True,
                        "status": "valid",
                        "policy": "strict",
                        "confidence": 1.0,
                        "repairs": [],
                        "trace": [],
                        "schema_errors": [],
                        "parsed": {"a": 1},
                        "repaired_text": '{\n  "a": 1\n}',
                        "diff": "",
                        "patch": [],
                    },
                )
            if path == "/v1/heal/batch":
                return httpx.Response(
                    200,
                    json={
                        "total": 1,
                        "valid": 1,
                        "repaired": 0,
                        "unrecoverable": 0,
                        "schema_invalid": 0,
                        "avg_confidence": 1.0,
                        "results": [],
                    },
                )
            if path == "/v1/validate":
                return httpx.Response(200, json={"valid": True, "errors": []})
            if path == "/v1/eval/coding":
                return httpx.Response(
                    200,
                    json={
                        "total_samples": 1,
                        "overall_pass_at_k": {"pass@1": 1.0},
                        "raw_pass_at_k": {"pass@1": 1.0},
                        "taxonomy_breakdown": {},
                        "results": [],
                    },
                )
            return httpx.Response(404, json={"detail": "Not found"})

        with (
            HealerClient(transport=httpx.MockTransport(lambda req: httpx.Response(404, json={"detail": "missing"}))) as err_client,
            pytest.raises(SdkApiError),
        ):
            err_client.list_presets()

        with (
            HealerClient(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=["not-a-dict"]))) as bad_client,
            pytest.raises(SdkApiError),
        ):
            bad_client.list_presets()

        from json_healer.schemas import (
            CodingEvalBatchRequest,
            CodingEvalSampleSchema,
            HealingPolicy,
        )

        eval_req = CodingEvalBatchRequest(
            samples=[
                CodingEvalSampleSchema(
                    sample_id="SDK-1",
                    preset="defect_report",
                    taxonomy="markdown_fence",
                    candidates=['{"tool":"lint","severity":"LOW","line":1,"fix":"ok fix"}'],
                )
            ],
            k_values=[1],
        )

        with HealerClient(transport=httpx.MockTransport(_sync_handler)) as sc:
            assert sc.health().status == "ok"
            assert "healer_outcomes_total" in sc.metrics()
            assert sc.heal('{"a": 1}').ok
            assert sc.heal_batch(['{"a": 1}']).total == 1
            assert sc.validate({"a": 1}, {"type": "object"}).valid
            assert sc.eval_coding(eval_req).total_samples == 1
            assert "defect_report" in sc.list_presets()

        async def _run() -> None:
            transport = httpx.ASGITransport(app=app)
            async with AsyncHealerClient(transport=transport) as client:
                h = await client.health()
                assert h.status == "ok"
                res = await client.heal(
                    "```json\n{tool: 'lint', severity: 'HIGH', line: 3, fix: 'ok fix'}\n```",
                    policy=HealingPolicy.STRICT,
                )
                assert res.ok
                b = await client.heal_batch(['{"a": 1}', '{b: 2,}'])
                assert b.total == 2
                presets = await client.list_presets()
                assert "defect_report" in presets
                val = await client.validate({"a": 1}, {"type": "object", "required": ["a"]})
                assert val.valid
                ev = await client.eval_coding(eval_req)
                assert ev.total_samples == 1

            async with AsyncHealerClient(
                transport=httpx.MockTransport(lambda req: httpx.Response(200, json=["bad"]))
            ) as bad_async:
                with pytest.raises(SdkApiError):
                    await bad_async.list_presets()

        asyncio.run(_run())
