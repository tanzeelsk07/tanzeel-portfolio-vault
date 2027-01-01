"""Locust load-test scenarios targeting upi-expense-reconciler FastAPI endpoints."""

from __future__ import annotations

import json
from datetime import datetime

from locust import HttpUser, between, task


def _sample_batch_payload() -> dict[str, object]:
    now = datetime(2026, 10, 15, 10, 30, 0).isoformat()
    return {
        "batch_label": "locust-load",
        "persist": False,
        "upi_rows": [
            {
                "tx_id": f"LOC-U-{i}",
                "ref_id": f"720000000{i:03d}",
                "tx_date": now,
                "merchant": "FreshMart Grocery" if i % 2 == 0 else "Swiggy Foods",
                "category": "Groceries" if i % 2 == 0 else "Dining",
                "tx_type": "DEBIT",
                "status": "COMPLETED",
                "amount": 250.0 + i * 17.5,
                "institution": "phonepe",
            }
            for i in range(1, 21)
        ],
        "bank_rows": [
            {
                "bank_id": f"LOC-B-{i}",
                "ref_id": f"720000000{i:03d}",
                "tx_date": now,
                "status": "PENDING" if i == 5 else "SETTLED",
                "amount": 250.0 + i * 17.5,
                "institution": "hdfc",
            }
            for i in range(1, 21)
        ],
    }


SAMPLE_CSV = (
    "tx_id,ref_id,date,merchant,category,type,status,amount\n"
    "U1,610000000001,2026-10-01 09:00,FreshMart Grocery,Groceries,DEBIT,COMPLETED,842.50\n"
    "U2,610000000002,2026-10-01 09:10,FreshMart Grocery,Groceries,DEBIT,COMPLETED,842.50\n"
)


class ReconcilerApiUser(HttpUser):
    """Simulates a mixed read/write fintech ops workload."""

    wait_time = between(0.2, 1.0)

    @task(4)
    def health(self) -> None:
        self.client.get("/health", name="/health")

    @task(2)
    def list_parsers(self) -> None:
        self.client.get("/v1/parsers", name="/v1/parsers")

    @task(3)
    def reconcile_json(self) -> None:
        payload = _sample_batch_payload()
        self.client.post(
            "/v1/reconcile",
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            name="/v1/reconcile",
        )

    @task(2)
    def profile_quality(self) -> None:
        self.client.post(
            "/v1/quality/profile",
            json={"institution": "generic_upi", "content": SAMPLE_CSV, "file_format": "csv"},
            name="/v1/quality/profile",
        )

    @task(1)
    def analytics_cashflow(self) -> None:
        self.client.get("/v1/analytics/cashflow", name="/v1/analytics/cashflow")

    @task(1)
    def scrape_metrics(self) -> None:
        self.client.get("/metrics", name="/metrics")
