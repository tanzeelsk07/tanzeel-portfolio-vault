"""Locust load-testing scenarios for multilingual-ai-eval-annotation FastAPI service."""

from __future__ import annotations

from locust import HttpUser, between, task


class AiEvalUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(2)
    def health(self) -> None:
        self.client.get("/health")

    @task(3)
    def compute_iaa(self) -> None:
        self.client.post(
            "/v1/iaa",
            json={"ratings_matrix": [[5, 5, 4], [2, 2, 2], [3, 3, 4], [1, 1, 1]], "metric_mode": "ordinal"},
        )

    @task(3)
    def grade_code(self) -> None:
        self.client.post(
            "/v1/coding/grade",
            json={"language": "python", "code": "def add(a: int, b: int) -> int:\n    return a + b\n"},
        )

    @task(2)
    def multilingual_audit(self) -> None:
        self.client.post(
            "/v1/multilingual/audit",
            json={
                "source_text": "Why did my refund show pending after 5 business days?",
                "target_text": "५ कार्य दिवसों के बाद भी मेरा रिफंड लंबित क्यों दिख रहा है?",
            },
        )
