"""Thread-safe Prometheus text-format metrics registry."""

from __future__ import annotations

import threading


class MetricsRegistry:
    """Minimal dependency-free Prometheus exposition registry."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests_total: dict[tuple[str, str, str], int] = {}
        self._latency_sum_ms: float = 0.0
        self._latency_count: int = 0
        self._frames_analyzed: int = 0
        self._rubric_scans: int = 0
        self._regressions_failed: int = 0

    def record_request(self, method: str, path: str, status: int, duration_ms: float) -> None:
        key = (method.upper(), path, str(status))
        with self._lock:
            self._requests_total[key] = self._requests_total.get(key, 0) + 1
            self._latency_sum_ms += duration_ms
            self._latency_count += 1

    def record_frames(self, count: int) -> None:
        with self._lock:
            self._frames_analyzed += max(0, count)

    def record_rubric_scan(self) -> None:
        with self._lock:
            self._rubric_scans += 1

    def record_regression_result(self, gate: str) -> None:
        if gate == "FAIL":
            with self._lock:
                self._regressions_failed += 1

    def render_prometheus(self) -> str:
        with self._lock:
            lines = [
                "# HELP ue5_qa_http_requests_total Total HTTP requests processed.",
                "# TYPE ue5_qa_http_requests_total counter",
            ]
            for (method, path, status), count in sorted(self._requests_total.items()):
                lines.append(
                    f'ue5_qa_http_requests_total{{method="{method}",path="{path}",status="{status}"}} {count}'
                )
            lines.extend(
                [
                    "# HELP ue5_qa_http_request_duration_ms_sum Cumulative HTTP request duration in ms.",
                    "# TYPE ue5_qa_http_request_duration_ms_sum counter",
                    f"ue5_qa_http_request_duration_ms_sum {self._latency_sum_ms:.3f}",
                    "# HELP ue5_qa_http_request_duration_ms_count HTTP request latency sample count.",
                    "# TYPE ue5_qa_http_request_duration_ms_count counter",
                    f"ue5_qa_http_request_duration_ms_count {self._latency_count}",
                    "# HELP ue5_qa_frames_analyzed_total Total telemetry frames analyzed.",
                    "# TYPE ue5_qa_frames_analyzed_total counter",
                    f"ue5_qa_frames_analyzed_total {self._frames_analyzed}",
                    "# HELP ue5_qa_rubric_scans_total Total C++ and Verse static rubric scans.",
                    "# TYPE ue5_qa_rubric_scans_total counter",
                    f"ue5_qa_rubric_scans_total {self._rubric_scans}",
                    "# HELP ue5_qa_regressions_failed_total Total build regression CI gates returning FAIL.",
                    "# TYPE ue5_qa_regressions_failed_total counter",
                    f"ue5_qa_regressions_failed_total {self._regressions_failed}",
                ]
            )
            return "\n".join(lines) + "\n"
