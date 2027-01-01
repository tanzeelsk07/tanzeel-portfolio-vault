"""Locust load-test script for ecommerce-ops-marketing-analytics (port 8006)."""

from __future__ import annotations

from locust import HttpUser, between, task


class EcomOpsUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(2)
    def health(self) -> None:
        self.client.get("/health")

    @task(3)
    def triage(self) -> None:
        self.client.post("/v1/support/triage", json={"body": "refund reversal pending UTR", "customer_tier": "vip", "order_value_inr": 6500})

    @task(2)
    def attribution(self) -> None:
        self.client.post(
            "/v1/marketing/attribution",
            json={
                "model": "position_based",
                "journeys": [{"journey_id": "j1", "conversion_revenue_inr": 2500, "touchpoints": [{"channel": "meta_ads", "days_before_conversion": 7}, {"channel": "upi", "days_before_conversion": 0.5}]}],
            },
        )

    @task(2)
    def ab_test(self) -> None:
        self.client.post(
            "/v1/marketing/ab-test",
            json={"control_visitors": 2000, "control_conversions": 100, "treatment_visitors": 2000, "treatment_conversions": 130},
        )
