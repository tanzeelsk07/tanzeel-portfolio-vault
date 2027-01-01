"""Thread-safe Prometheus OpenMetrics registry."""

from __future__ import annotations

import threading
from collections import defaultdict


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._http_requests: dict[tuple[str, str, str], int] = defaultdict(int)
        self._http_duration_sum: dict[tuple[str, str], float] = defaultdict(float)
        self._http_duration_count: dict[tuple[str, str], int] = defaultdict(int)
        self._http_errors: dict[tuple[str, str], int] = defaultdict(int)
        self._remediations: dict[str, int] = defaultdict(int)
        self._exports: dict[str, int] = defaultdict(int)

    def record_http(self, method: str, route: str, status_code: int, duration_s: float) -> None:
        with self._lock:
            self._http_requests[(method, route, str(status_code))] += 1
            self._http_duration_sum[(method, route)] += max(0.0, duration_s)
            self._http_duration_count[(method, route)] += 1
            if status_code >= 500:
                self._http_errors[(method, route)] += 1

    def record_remediation(self, *, achieved: bool) -> None:
        with self._lock:
            self._remediations["achieved" if achieved else "constrained"] += 1

    def record_export(self, fmt: str) -> None:
        with self._lock:
            self._exports[fmt] += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP token_studio_http_requests_total Total HTTP requests handled.",
            "# TYPE token_studio_http_requests_total counter",
        ]
        with self._lock:
            for (m, r, s), v in sorted(self._http_requests.items()):
                lines.append(f'token_studio_http_requests_total{{method="{m}",route="{r}",status="{s}"}} {v}')
            lines.extend([
                "# HELP token_studio_http_request_duration_seconds HTTP latency summary.",
                "# TYPE token_studio_http_request_duration_seconds summary",
            ])
            for (m, r), total in sorted(self._http_duration_sum.items()):
                cnt = self._http_duration_count[(m, r)]
                lines.append(f'token_studio_http_request_duration_seconds_sum{{method="{m}",route="{r}"}} {total:.6f}')
                lines.append(f'token_studio_http_request_duration_seconds_count{{method="{m}",route="{r}"}} {cnt}')
            lines.extend([
                "# HELP token_studio_http_errors_total Total HTTP 5xx errors.",
                "# TYPE token_studio_http_errors_total counter",
            ])
            for (m, r), v in sorted(self._http_errors.items()):
                lines.append(f'token_studio_http_errors_total{{method="{m}",route="{r}"}} {v}')
            lines.extend([
                "# HELP token_studio_remediations_total OKLCH remediation outcomes.",
                "# TYPE token_studio_remediations_total counter",
            ])
            for outcome, v in sorted(self._remediations.items()):
                lines.append(f'token_studio_remediations_total{{outcome="{outcome}"}} {v}')
            lines.extend([
                "# HELP token_studio_exports_total Token export calls by target format.",
                "# TYPE token_studio_exports_total counter",
            ])
            for fmt, v in sorted(self._exports.items()):
                lines.append(f'token_studio_exports_total{{format="{fmt}"}} {v}')
        return "\n".join(lines) + "\n"

    def reset(self) -> None:
        with self._lock:
            self._http_requests.clear()
            self._http_duration_sum.clear()
            self._http_duration_count.clear()
            self._http_errors.clear()
            self._remediations.clear()
            self._exports.clear()


METRICS = MetricsRegistry()
