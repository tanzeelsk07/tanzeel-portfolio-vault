"""Integration tests for FastAPI routes, error handling, middleware, and static UI serving."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_metrics_and_static_ui(api_client: TestClient) -> None:
    r = api_client.get("/health", headers={"X-Request-ID": "req-test-1"})
    assert r.status_code == 200
    assert r.headers["X-Request-ID"] == "req-test-1"
    body = r.json()
    assert body["status"] == "ok"
    assert body["checks"]["presets_loaded"] >= 4

    root = api_client.get("/")
    assert root.status_code == 200
    assert "WCAG Design Token Studio" in root.text

    m = api_client.get("/metrics")
    assert m.status_code == 200
    assert "token_studio_http_requests_total" in m.text


def test_color_export_preset_and_ux_routes(api_client: TestClient, obsidian_tokens: dict[str, str]) -> None:
    aud = api_client.post("/v1/audit", json={"tokens": obsidian_tokens, "min_ratio": 4.5})
    assert aud.status_code == 200
    assert aud.json()["total_pairs"] > 0

    rem = api_client.post(
        "/v1/remediate",
        json={"fg_hex": "#444444", "bg_hex": "#06090e", "target_wcag": 4.5, "target_apca": 60.0},
    )
    assert rem.status_code == 200
    assert rem.json()["achieved"] is True

    cvd = api_client.post("/v1/cvd/audit", json={"tokens": {"a": "#d63b2f", "b": "#3a8f49"}, "min_delta_e": 0.08})
    assert cvd.status_code == 200
    assert cvd.json()["total_mode_pairs"] == 4

    exp = api_client.post("/v1/export", json={"tokens": obsidian_tokens, "format": "unreal_json"})
    assert exp.status_code == 200
    assert "SlateColorPalette" in exp.json()["output"]

    presets = api_client.get("/v1/presets")
    assert presets.status_code == 200
    assert len(presets.json()["presets"]) >= 4

    one = api_client.get("/v1/presets/obsidian_game_hud")
    assert one.status_code == 200
    assert "flat" in one.json()

    ux = api_client.post(
        "/v1/ux/audit",
        json={"focus_ring_fg": "#5ce1e6", "focus_ring_bg": "#06090e", "focus_outline_px": 2.0},
    )
    assert ux.status_code == 200
    assert ux.json()["passed"] is True


def test_domain_errors_and_payload_limit(api_client: TestClient) -> None:
    bad_color = api_client.post("/v1/remediate", json={"fg_hex": "nope", "bg_hex": "#000000"})
    assert bad_color.status_code == 400
    assert bad_color.json()["error_code"] == "INVALID_COLOR"

    missing_preset = api_client.get("/v1/presets/does_not_exist")
    assert missing_preset.status_code == 404
    assert missing_preset.json()["error_code"] == "PRESET_NOT_FOUND"

    too_big = api_client.post("/v1/audit", content=b"{}", headers={"Content-Length": str(10 * 1024 * 1024)})
    assert too_big.status_code == 413
    assert too_big.json()["error_code"] == "PAYLOAD_TOO_LARGE"
