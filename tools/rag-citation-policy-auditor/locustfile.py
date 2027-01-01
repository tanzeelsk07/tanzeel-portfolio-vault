"""Locust load-test profile for rag-citation-policy-auditor FastAPI endpoints."""

from __future__ import annotations

import random

from locust import HttpUser, between, task

_CASES = [
    {
        "source_text": "Clause 4.2: Refunds up to ₹5,000 are reviewed after return inspection within 7 days. No fixed payout deadline for disputes pending bank reconciliation.",
        "answer_text": "Refunds up to ₹5,000 are reviewed after return inspection within 7 days [1].",
        "policy_packs": ["enterprise_ai_grounding"],
        "persist": False,
    },
    {
        "source_text": "खंड 4.2: रिफंड ₹5,000 तक वापसी जांच के बाद 7 कार्य दिवसों में समीक्षा की जाती है।",
        "answer_text": "अंतिम चरण में अतिरिक्त शुल्क जुड़ेगा और आपकी वापसी तुरंत गारंटीड मिलेगी।",
        "policy_packs": ["indian_consumer_rights", "enterprise_ai_grounding"],
        "persist": False,
    },
    {
        "source_text": "Section 9.2: General liability is capped at 12 months fees paid.",
        "answer_text": "Vendor imposes unlimited liability and customer irrevocably assigns all customer data.",
        "policy_packs": ["commercial_saas_legal"],
        "persist": False,
    },
]


class AuditorApiUser(HttpUser):
    wait_time = between(0.05, 0.3)

    @task(6)
    def audit_single(self) -> None:
        self.client.post("/v1/audit", json=random.choice(_CASES), name="/v1/audit")

    @task(2)
    def list_policies(self) -> None:
        self.client.get("/v1/policies", name="/v1/policies")

    @task(1)
    def health(self) -> None:
        self.client.get("/health", name="/health")
