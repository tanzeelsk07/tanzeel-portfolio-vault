"""Locust load-test scenario for the UE5 GameDev QA FastAPI service."""

from __future__ import annotations

from locust import HttpUser, between, task


class Ue5QaUser(HttpUser):
    wait_time = between(0.2, 0.8)

    @task(2)
    def check_health(self) -> None:
        self.client.get("/health")

    @task(4)
    def analyze_telemetry(self) -> None:
        frames = [
            {
                "frame_index": i,
                "frame_time_ms": 11.4 + (i % 5) * 0.6,
                "game_thread_ms": 5.8,
                "render_thread_ms": 4.9,
                "rhi_thread_ms": 2.3,
                "gpu_time_ms": 10.7,
                "draw_calls": 1480,
                "overdraw_ratio": 1.7,
                "memory_mb": 3440.0,
            }
            for i in range(60)
        ]
        self.client.post("/v1/telemetry/analyze", json={"build_id": "load-test", "frames": frames})

    @task(3)
    def grade_cpp_snippet(self) -> None:
        self.client.post(
            "/v1/rubric/grade",
            json={
                "language": "cpp",
                "code": "UCLASS()\nclass AFoo : public AActor { GENERATED_BODY() AActor* Raw; };\n",
                "filename": "LoadTest.h",
            },
        )
