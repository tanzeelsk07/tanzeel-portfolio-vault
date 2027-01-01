"""Tests for CLI entrypoints (legacy + v3 subcommands), sync/async SDK, and logging."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from token_studio.api.app import create_app
from token_studio.cli import main, main_legacy
from token_studio.exceptions import SdkApiError
from token_studio.logging_config import JsonFormatter, configure_logging
from token_studio.schemas import ExportFormat, UxAuditRequest
from token_studio.sdk import AsyncTokenStudioClient, TokenStudioClient


def _write_tokens(tmp_path: Path) -> Path:
    p = tmp_path / "pal.json"
    p.write_text(json.dumps({"abyss": "#06090e", "ivory": "#f6f1e7", "ember": "#ff6b35"}), encoding="utf-8")
    return p


def test_cli_legacy_and_v3(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    tok = _write_tokens(tmp_path)
    assert main_legacy(["--tokens", str(tok), "--format", "summary"]) == 0
    assert "pairs=6" in capsys.readouterr().out
    assert main_legacy(["--tokens", str(tok), "--format", "json"]) == 0
    assert "total_pairs" in capsys.readouterr().out

    assert main([]) == 0
    capsys.readouterr()
    assert main(["--tokens", str(tok), "--fix-fg", "#444444", "#06090e"]) == 0
    assert capsys.readouterr().out.strip().startswith("#")
    assert main(["--tokens", str(tok), "--cvd", "deuteranopia", "--export", "css"]) == 0
    assert "--color-abyss" in capsys.readouterr().out
    assert main(["--tokens", str(tok)]) == 0
    assert "abyss/ivory" in capsys.readouterr().out

    assert main(["audit", "--tokens", str(tok)]) == 0
    assert "wcag_ratio" in capsys.readouterr().out
    assert main(["remediate", "#444444", "#06090e", "--wcag", "4.5"]) == 0
    assert json.loads(capsys.readouterr().out)["achieved"] is True
    assert main(["cvd", "--tokens", str(tok)]) == 0
    assert "separation_rate" in capsys.readouterr().out
    assert main(["export", "--tokens", str(tok), "--format", "unreal_ini"]) == 0
    assert "SlateCore.DesignTokenTheme" in capsys.readouterr().out

    spec = tmp_path / "ux.json"
    spec.write_text(json.dumps({"focus_ring_fg": "#5ce1e6", "focus_ring_bg": "#06090e"}), encoding="utf-8")
    assert main(["ux-check", "--spec", str(spec)]) == 0
    assert json.loads(capsys.readouterr().out)["passed"] is True

    oa_out = tmp_path / "openapi.json"
    assert main(["openapi", "--out", str(oa_out)]) == 0
    assert oa_out.is_file()
    assert main(["openapi"]) == 0
    assert "openapi" in capsys.readouterr().out


def test_sync_and_async_sdk(api_client: TestClient) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        resp = api_client.request(request.method, str(request.url.path), content=request.content, headers=dict(request.headers))
        return httpx.Response(resp.status_code, json=resp.json())

    transport = httpx.MockTransport(handler)
    with TokenStudioClient(client=httpx.Client(base_url="http://testserver", transport=transport)) as cli:
        assert cli.health().status == "ok"
        assert cli.audit_palette({"a": "#000000", "b": "#ffffff"}).total_pairs == 2
        assert cli.remediate("#444444", "#06090e").achieved
        assert cli.audit_cvd({"a": "#000000", "b": "#ffffff"}).separation_rate == 1.0
        assert cli.export({"a": "#000000"}, ExportFormat.W3C).token_count == 1
        assert cli.audit_ux(UxAuditRequest()).passed
        assert len(cli.list_presets()) >= 4
        assert cli.get_preset("obsidian_game_hud")["id"] == "obsidian_game_hud"
        with pytest.raises(SdkApiError):
            cli.get_preset("missing_preset")

    @pytest.mark.anyio
    async def _run_async() -> None:
        pass

    import asyncio

    async def exercise_async() -> None:
        async_transport = httpx.ASGITransport(app=create_app())
        async with AsyncTokenStudioClient(
            client=httpx.AsyncClient(base_url="http://testserver", transport=async_transport)
        ) as acli:
            assert (await acli.health()).status == "ok"
            assert (await acli.audit_palette({"a": "#000000", "b": "#ffffff"})).total_pairs == 2
            assert (await acli.remediate("#444444", "#06090e")).achieved
            assert (await acli.audit_cvd({"a": "#000000", "b": "#ffffff"})).separation_rate == 1.0
            assert (await acli.export({"a": "#000000"}, ExportFormat.CSS)).token_count == 1
            assert (await acli.audit_ux(UxAuditRequest())).passed

    asyncio.run(exercise_async())


def test_logging_formatter_json_and_text() -> None:
    configure_logging(level="INFO", fmt="json", service_name="test-studio")
    configure_logging(level="DEBUG", fmt="text", service_name="test-studio")
    fmt = JsonFormatter()
    rec = logging.LogRecord("token_studio.test", logging.INFO, __file__, 1, "evt", (), None)
    rec.route = "/health"  # type: ignore[attr-defined]
    parsed: dict[str, Any] = json.loads(fmt.format(rec))
    assert parsed["event"] == "evt"
    assert parsed["route"] == "/health"
