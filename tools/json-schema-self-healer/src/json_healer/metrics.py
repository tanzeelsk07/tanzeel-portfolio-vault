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
        self._heal_outcomes: dict[tuple[str, str], int] = defaultdict(int)
        self._repairs_by_kind: dict[str, int] = defaultdict(int)

    def record_http(self, method: str, route: str, status_code: int, duration_s: float) -> None:
        with self._lock:
            self._http_requests[(method, route, str(status_code))] += 1
            self._http_duration_sum[(method, route)] += max(0.0, duration_s)
            self._http_duration_count[(method, route)] += 1
            if status_code >= 500:
                self._http_errors[(method, route)] += 1

    def record_heal(self, *, policy: str, outcome: str, repair_kinds: list[str]) -> None:
        with self._lock:
            self._heal_outcomes[(policy, outcome)] += 1
            for rk in repair_kinds:
                self._repairs_by_kind[rk] += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP healer_http_requests_total Total HTTP requests handled.",
            "# TYPE healer_http_requests_total counter",
        ]
        with self._lock:
            for (m, r, s), v in sorted(self._http_requests.items()):
                lines.append(f'healer_http_requests_total{{method="{m}",route="{r}",status="{s}"}} {v}')
            lines.extend([
                "# HELP healer_http_request_duration_seconds HTTP latency summary.",
                "# TYPE healer_http_request_duration_seconds summary",
            ])
            for (m, r), total in sorted(self._http_duration_sum.items()):
                cnt = self._http_duration_count[(m, r)]
                lines.append(f'healer_http_request_duration_seconds_sum{{method="{m}",route="{r}"}} {total:.6f}')
                lines.append(f'healer_http_request_duration_seconds_count{{method="{m}",route="{r}"}} {cnt}')
            lines.extend([
                "# HELP healer_http_errors_total Total HTTP 5xx errors.",
                "# TYPE healer_http_errors_total counter",
            ])
            for (m, r), v in sorted(self._http_errors.items()):
                lines.append(f'healer_http_errors_total{{method="{m}",route="{r}"}} {v}')
            lines.extend([
                "# HELP healer_outcomes_total Total heal requests by policy and outcome.",
                "# TYPE healer_outcomes_total counter",
            ])
            for (pol, out), v in sorted(self._heal_outcomes.items()):
                lines.append(f'healer_outcomes_total{{policy="{pol}",outcome="{out}"}} {v}')
            lines.extend([
                "# HELP healer_repairs_total Repair operations emitted by kind.",
                "# TYPE healer_repairs_total counter",
            ])
            for kind, v in sorted(self._repairs_by_kind.items()):
                lines.append(f'healer_repairs_total{{kind="{kind}"}} {v}')
        return "\n".join(lines) + "\n"

    def reset(self) -> None:
        with self._lock:
            self._http_requests.clear()
            self._http_duration_sum.clear()
            self._http_duration_count.clear()
            self._http_errors.clear()
            self._heal_outcomes.clear()
            self._repairs_by_kind.clear()


METRICS = MetricsRegistry()
