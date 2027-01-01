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
        self._tickets_triaged: dict[str, int] = defaultdict(int)
        self._attribution_runs: dict[str, int] = defaultdict(int)

    def record_http(self, method: str, route: str, status_code: int, duration_s: float) -> None:
        with self._lock:
            self._http_requests[(method, route, str(status_code))] += 1
            self._http_duration_sum[(method, route)] += max(0.0, duration_s)
            self._http_duration_count[(method, route)] += 1
            if status_code >= 500:
                self._http_errors[(method, route)] += 1

    def record_ticket(self, intent: str) -> None:
        with self._lock:
            self._tickets_triaged[intent] += 1

    def record_attribution(self, model: str) -> None:
        with self._lock:
            self._attribution_runs[model] += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP ecom_ops_http_requests_total Total HTTP requests handled.",
            "# TYPE ecom_ops_http_requests_total counter",
        ]
        with self._lock:
            for (m, r, s), v in sorted(self._http_requests.items()):
                lines.append(f'ecom_ops_http_requests_total{{method="{m}",route="{r}",status="{s}"}} {v}')
            lines.extend([
                "# HELP ecom_ops_http_request_duration_seconds HTTP latency summary.",
                "# TYPE ecom_ops_http_request_duration_seconds summary",
            ])
            for (m, r), total in sorted(self._http_duration_sum.items()):
                cnt = self._http_duration_count[(m, r)]
                lines.append(f'ecom_ops_http_request_duration_seconds_sum{{method="{m}",route="{r}"}} {total:.6f}')
                lines.append(f'ecom_ops_http_request_duration_seconds_count{{method="{m}",route="{r}"}} {cnt}')
            lines.extend([
                "# HELP ecom_ops_http_errors_total Total HTTP 5xx errors.",
                "# TYPE ecom_ops_http_errors_total counter",
            ])
            for (m, r), v in sorted(self._http_errors.items()):
                lines.append(f'ecom_ops_http_errors_total{{method="{m}",route="{r}"}} {v}')
            lines.extend([
                "# HELP ecom_ops_tickets_triaged_total Tickets classified by intent.",
                "# TYPE ecom_ops_tickets_triaged_total counter",
            ])
            for intent, v in sorted(self._tickets_triaged.items()):
                lines.append(f'ecom_ops_tickets_triaged_total{{intent="{intent}"}} {v}')
            lines.extend([
                "# HELP ecom_ops_attribution_runs_total Attribution runs by model.",
                "# TYPE ecom_ops_attribution_runs_total counter",
            ])
            for model, v in sorted(self._attribution_runs.items()):
                lines.append(f'ecom_ops_attribution_runs_total{{model="{model}"}} {v}')
        return "\n".join(lines) + "\n"

    def reset(self) -> None:
        with self._lock:
            self._http_requests.clear()
            self._http_duration_sum.clear()
            self._http_duration_count.clear()
            self._http_errors.clear()
            self._tickets_triaged.clear()
            self._attribution_runs.clear()


METRICS = MetricsRegistry()
