"""FastAPI integration tests covering all routes, exports, observability, and error payloads."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient


def test_health_metrics_and_parsers(api_client: TestClient) -> None:
    h = api_client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    assert "X-Request-ID" in h.headers

    p = api_client.get("/v1/parsers")
    assert p.status_code == 200 and len(p.json()) >= 10

    det = api_client.post("/v1/parsers/detect", json={"headers": ["narration", "chq_ref_no", "value_dt", "withdrawal_amt", "deposit_amt"]})
    assert det.status_code == 200 and det.json()["detected_institution"] == "hdfc"

    m = api_client.get("/metrics")
    assert m.status_code == 200
    assert "upi_http_requests_total" in m.text


def test_reconcile_json_upload_analytics_and_exports(api_client: TestClient, data_dir: Path) -> None:
    now = datetime(2026, 10, 10, 12, 0).isoformat()
    req = {
        "batch_label": "api-json-batch",
        "upi_rows": [
            {"tx_id": "A1", "ref_id": "R101", "tx_date": now, "merchant": "Swiggy", "category": "Dining", "tx_type": "DEBIT", "status": "COMPLETED", "amount": 400.0},
            {"tx_id": "A2", "ref_id": "R102", "tx_date": now, "merchant": "Zomato", "category": "Dining", "tx_type": "DEBIT", "status": "COMPLETED", "amount": 600.0},
        ],
        "bank_rows": [
            {"bank_id": "B1", "ref_id": "R101", "tx_date": now, "status": "SETTLED", "amount": 400.0},
            {"bank_id": "B2", "ref_id": "R102", "tx_date": now, "status": "PENDING", "amount": 600.0},
        ],
    }
    res = api_client.post("/v1/reconcile", json=req)
    assert res.status_code == 200
    body = res.json()
    bid = body["batch_id"]
    assert body["summary"]["clean_matches"] == 1
    assert body["anomaly_counts"]["PENDING_VS_SETTLED"] == 1

    assert len(api_client.get("/v1/batches").json()) == 1
    assert api_client.get(f"/v1/batches/{bid}").status_code == 200
    assert api_client.get("/v1/batches/does-not-exist").status_code == 404

    anoms = api_client.get("/v1/anomalies", params={"batch_id": bid, "severity": "CRITICAL"})
    assert anoms.status_code == 200 and anoms.json()["total"] == 1
    fid = anoms.json()["items"][0]["finding_id"]
    assert api_client.get(f"/v1/anomalies/{fid}").status_code == 200
    assert api_client.get("/v1/anomalies/NOPE").status_code == 404

    for fmt in ("json", "csv", "md", "html"):
        exp = api_client.get(f"/v1/reports/{bid}/export", params={"format": fmt})
        assert exp.status_code == 200 and len(exp.text) > 20

    # Multipart upload with real sample CSVs
    with (data_dir / "sample_upi.csv").open("rb") as uf, (data_dir / "sample_bank.csv").open("rb") as bf:
        up = api_client.post(
            "/v1/reconcile/upload",
            files={"upi_file": ("sample_upi.csv", uf, "text/csv"), "bank_file": ("sample_bank.csv", bf, "text/csv")},
            data={"batch_label": "upload-test"},
        )
    assert up.status_code == 200
    assert up.json()["quality_upi"]["valid_rows"] == 10

    # Quality profile endpoint
    qp = api_client.post(
        "/v1/quality/profile",
        json={"institution": "generic_upi", "content": (data_dir / "sample_upi.csv").read_text(encoding="utf-8"), "file_format": "csv"},
    )
    assert qp.status_code == 200 and qp.json()["valid_rows"] == 10

    # Analytics endpoints
    for route in ("/v1/analytics/cashflow", "/v1/analytics/merchants", "/v1/analytics/categories", "/v1/analytics/sla", "/v1/analytics/cohorts"):
        r = api_client.get(route)
        assert r.status_code == 200 and isinstance(r.json(), list)

    # Oversized upload guard
    big = api_client.post("/v1/reconcile/upload", content=b"x" * (600 * 1024), headers={"Content-Type": "text/plain"})
    assert big.status_code == 413
