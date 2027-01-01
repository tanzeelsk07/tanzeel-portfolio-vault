"""FastAPI integration tests covering health, Prometheus metrics, healing, validation, eval, and errors."""

from __future__ import annotations

from fastapi.testclient import TestClient


class TestApiIntegration:
    def test_health_metrics_and_workbench_index(self, client: TestClient) -> None:
        r_health = client.get("/health")
        assert r_health.status_code == 200
        body = r_health.json()
        assert body["status"] == "ok"
        assert body["service"] == "json-schema-self-healer"
        assert body["checks"]["taxonomies_registered"] == 12
        assert "X-Request-ID" in r_health.headers

        r_idx = client.get("/")
        assert r_idx.status_code == 200
        assert "json-schema-self-healer" in r_idx.text

    def test_heal_single_and_batch_and_metrics_increment(self, client: TestClient, defect_schema: dict[str, object]) -> None:
        raw = "```json\n{tool: 'scan_sql_nulls', severity: 'CRITICAL', line: 0x10, fix: 'Bind param',}\n```"
        r = client.post("/v1/heal", json={"raw": raw, "schema": defect_schema, "policy": "strict"})
        assert r.status_code == 200
        data = r.json()
        assert data["ok"] is True
        assert data["status"] == "repaired"
        assert data["parsed"]["line"] == 16
        assert len(data["trace"]) >= 3

        r_batch = client.post(
            "/v1/heal/batch",
            json={
                "payloads": [
                    '{"tool": "ok_tool", "severity": "LOW", "line": 2, "fix": "Add guard"}',
                    raw,
                    "Just plain prose with no JSON.",
                    '{"tool": "x", "severity": "BAD", "line": 0, "fix": "y"}',
                ],
                "schema": defect_schema,
                "policy": "strict",
            },
        )
        assert r_batch.status_code == 200
        b = r_batch.json()
        assert b["total"] == 4
        assert b["valid"] == 1
        assert b["repaired"] == 1
        assert b["unrecoverable"] == 1
        assert b["schema_invalid"] == 1

        r_metrics = client.get("/metrics")
        assert r_metrics.status_code == 200
        assert "healer_outcomes_total" in r_metrics.text
        assert "healer_http_requests_total" in r_metrics.text

    def test_validate_presets_taxonomies_and_error_mapping(self, client: TestClient, defect_schema: dict[str, object]) -> None:
        r_val = client.post(
            "/v1/validate",
            json={
                "data": {"tool": "lint", "severity": "HIGH", "line": 5, "fix": "Check null"},
                "schema": defect_schema,
            },
        )
        assert r_val.status_code == 200
        assert r_val.json()["valid"] is True

        r_presets = client.get("/v1/presets")
        assert r_presets.status_code == 200
        assert "defect_report" in r_presets.json()

        r_preset = client.get("/v1/presets/sql_query_call")
        assert r_preset.status_code == 200
        assert r_preset.json()["title"] == "SQL Tool-Call Envelope"

        r_404 = client.get("/v1/presets/does_not_exist")
        assert r_404.status_code == 404
        assert r_404.json()["error_code"] == "PRESET_NOT_FOUND"

        r_tax = client.get("/v1/taxonomies")
        assert r_tax.status_code == 200
        assert r_tax.json()["total"] == 12

    def test_coding_eval_endpoint(self, client: TestClient) -> None:
        r = client.post(
            "/v1/eval/coding",
            json={
                "k_values": [1, 2],
                "samples": [
                    {
                        "sample_id": "API-01",
                        "preset": "defect_report",
                        "taxonomy": "markdown_fence",
                        "policy": "permissive",
                        "candidates": [
                            '```json\n{"tool": "lint", "severity": "MEDIUM", "line": 12, "fix": "Fix bug"}\n```',
                            '{"tool": "lint", "severity": "HIGH", "line": 3, "fix": "Add test"}',
                        ],
                    }
                ],
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["total_samples"] == 1
        assert body["overall_pass_at_k"]["pass@1"] == 1.0
        assert body["raw_pass_at_k"]["pass@1"] == 0.5

    def test_payload_too_large_guard(self, client: TestClient) -> None:
        r = client.post(
            "/v1/heal",
            content=b'{"raw":"' + b"x" * (9 * 1024 * 1024) + b'"}',
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 413
        assert r.json()["error_code"] == "PAYLOAD_TOO_LARGE"
