"""FastAPI integration tests covering /health, /metrics, /v1/audit, batch, reports, policies, history, and trends."""

from __future__ import annotations

from fastapi.testclient import TestClient


class TestApiIntegration:
    def test_health_ui_and_metrics(self, client: TestClient) -> None:
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["checks"]["policy_packs_loaded"] == 3
        assert body["checks"]["total_rules"] == 17
        assert "X-Request-ID" in r.headers

        r_ui = client.get("/")
        assert r_ui.status_code == 200
        assert "rag-citation-policy-auditor" in r_ui.text

    def test_audit_single_batch_export_history_and_trends(self, client: TestClient) -> None:
        r = client.post(
            "/v1/audit",
            json={
                "source_text": "Clause 4.2: Refunds up to ₹5,000 are reviewed after inspection.",
                "answer_text": "Refunds up to ₹5,000 are reviewed after inspection [1].",
                "policy_packs": ["enterprise_ai_grounding"],
                "document_ref": "api-doc-1",
                "persist": True,
            },
        )
        assert r.status_code == 200
        data = r.json()
        audit_id = data["audit_id"]
        assert data["summary"]["compliance_status"] == "PASS"

        assert client.get(f"/v1/audits/{audit_id}").status_code == 200
        assert "<!doctype html>" in client.get(f"/v1/audits/{audit_id}/report?fmt=html").text
        assert "# RAG Citation" in client.get(f"/v1/audits/{audit_id}/report?fmt=md").text
        assert client.get(f"/v1/audits/{audit_id}/report?fmt=json").json()["audit_id"] == audit_id

        r_batch = client.post(
            "/v1/audit/batch",
            json={
                "items": [
                    {
                        "source_text": "Clause 4.2: Refunds up to ₹5,000 are reviewed.",
                        "answer_text": "Refunds up to ₹5,000 are reviewed.",
                        "policy_packs": ["enterprise_ai_grounding"],
                    },
                    {
                        "source_text": "Clause 9.1: Liability capped.",
                        "answer_text": "Vendor demands unlimited liability and PAN ABCDE1234F leaked.",
                        "policy_packs": ["commercial_saas_legal"],
                    },
                ]
            },
        )
        assert r_batch.status_code == 200
        b = r_batch.json()
        assert b["total"] == 2
        assert b["passed"] == 1
        assert b["blocked"] == 1

        hist = client.get("/v1/history?limit=10").json()
        assert len(hist) >= 3
        trends = client.get("/v1/trends?days=7").json()
        assert trends

        r_metrics = client.get("/metrics")
        assert r_metrics.status_code == 200
        assert "auditor_runs_total" in r_metrics.text
        assert "auditor_http_requests_total" in r_metrics.text

    def test_policy_endpoints_and_error_handling(self, client: TestClient) -> None:
        packs = client.get("/v1/policies").json()
        assert len(packs) == 3

        detail = client.get("/v1/policies/indian_consumer_rights")
        assert detail.status_code == 200
        assert len(detail.json()["rules"]) == 7

        assert client.get("/v1/policies/missing").status_code == 404
        assert client.get("/v1/audits/AUD-MISSING").status_code == 404

        r_val = client.post(
            "/v1/policies/validate",
            json={
                "pack": {
                    "pack_id": "custom_ok",
                    "name": "Custom",
                    "description": "ok",
                    "rules": [
                        {
                            "rule_id": "R1",
                            "title": "t",
                            "severity": "INFO",
                            "category": "c",
                            "description": "d",
                            "predicate": "regex",
                            "patterns": ["test"],
                        }
                    ],
                }
            },
        )
        assert r_val.status_code == 200
        assert r_val.json()["pack_id"] == "custom_ok"

    def test_payload_too_large_guard(self, client: TestClient) -> None:
        r = client.post(
            "/v1/audit",
            content=b'{"source_text":"' + b"x" * (9 * 1024 * 1024) + b'"}',
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 413
        assert r.json()["error_code"] == "PAYLOAD_TOO_LARGE"
