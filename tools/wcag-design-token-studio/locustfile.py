"""Locust load-test scenarios for wcag-design-token-studio FastAPI service."""

from __future__ import annotations

from locust import HttpUser, between, task


class TokenStudioUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(2)
    def health(self) -> None:
        self.client.get("/health")

    @task(3)
    def audit_palette(self) -> None:
        self.client.post(
            "/v1/audit",
            json={
                "tokens": {
                    "abyss": "#06090e",
                    "panel": "#0c131d",
                    "ivory": "#f6f1e7",
                    "brass": "#e8b86d",
                    "ember": "#ff6b35",
                },
                "min_ratio": 4.5,
            },
        )

    @task(3)
    def remediate(self) -> None:
        self.client.post(
            "/v1/remediate",
            json={"fg_hex": "#705d40", "bg_hex": "#0c131d", "target_wcag": 4.5, "target_apca": 60.0},
        )

    @task(2)
    def cvd_audit(self) -> None:
        self.client.post(
            "/v1/cvd/audit",
            json={"tokens": {"danger": "#d55e00", "ok": "#56b4e9", "warn": "#f0e442", "info": "#0072b2"}},
        )

    @task(1)
    def export_unreal(self) -> None:
        self.client.post(
            "/v1/export",
            json={"tokens": {"bg": "#06090e", "fg": "#f6f1e7"}, "format": "unreal_json"},
        )
