"""Thread-safe Prometheus/OpenMetrics text exposition registry (zero extra dependencies)."""

from __future__ import annotations

import threading
from collections import defaultdict


class MetricsRegistry:
    """Tracks HTTP requests, latencies, and reconciliation domain counters."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._http_requests: dict[tuple[str, str, str], int] = defaultdict(int)
        self._http_duration_sum: dict[tuple[str, str], float] = defaultdict(float)
        self._http_duration_count: dict[tuple[str, str], int] = defaultdict(int)
        self._http_errors: dict[tuple[str, str], int] = defaultdict(int)
        self._anomalies_total: dict[str, int] = defaultdict(int)
        self._batches_total: int = 0
        self._rows_processed_total: int = 0
        self._rows_quarantined_total: int = 0

    def record_http(self, method: str, route: str, status_code: int, duration_seconds: float) -> None:
        status_str = str(status_code)
        with self._lock:
            self._http_requests[(method, route, status_str)] += 1
            self._http_duration_sum[(method, route)] += max(0.0, duration_seconds)
            self._http_duration_count[(method, route)] += 1
            if status_code >= 500:
                self._http_errors[(method, route)] += 1

    def record_reconciliation(
        self,
        *,
        rows_processed: int,
        rows_quarantined: int,
        anomaly_counts: dict[str, int],
    ) -> None:
        with self._lock:
            self._batches_total += 1
            self._rows_processed_total += max(0, rows_processed)
            self._rows_quarantined_total += max(0, rows_quarantined)
            for code, count in anomaly_counts.items():
                self._anomalies_total[code] += max(0, count)

    def render_prometheus(self) -> str:
        lines = [
            "# HELP upi_http_requests_total Total HTTP requests handled.",
            "# TYPE upi_http_requests_total counter",
        ]
        with self._lock:
            for (method, route, status), val in sorted(self._http_requests.items()):
                lines.append(
                    f'upi_http_requests_total{{method="{method}",route="{route}",status="{status}"}} {val}'
                )
            lines.extend([
                "# HELP upi_http_request_duration_seconds HTTP request duration summary.",
                "# TYPE upi_http_request_duration_seconds summary",
            ])
            for (method, route), total in sorted(self._http_duration_sum.items()):
                cnt = self._http_duration_count[(method, route)]
                lines.append(
                    f'upi_http_request_duration_seconds_sum{{method="{method}",route="{route}"}} {total:.6f}'
                )
                lines.append(
                    f'upi_http_request_duration_seconds_count{{method="{method}",route="{route}"}} {cnt}'
                )
            lines.extend([
                "# HELP upi_http_errors_total Total HTTP 5xx server errors.",
                "# TYPE upi_http_errors_total counter",
            ])
            for (method, route), val in sorted(self._http_errors.items()):
                lines.append(f'upi_http_errors_total{{method="{method}",route="{route}"}} {val}')
            lines.extend([
                "# HELP upi_reconciliation_batches_total Total reconciliation batches processed.",
                "# TYPE upi_reconciliation_batches_total counter",
                f"upi_reconciliation_batches_total {self._batches_total}",
                "# HELP upi_rows_processed_total Total ledger rows processed.",
                "# TYPE upi_rows_processed_total counter",
                f"upi_rows_processed_total {self._rows_processed_total}",
                "# HELP upi_rows_quarantined_total Total malformed rows quarantined during parsing.",
                "# TYPE upi_rows_quarantined_total counter",
                f"upi_rows_quarantined_total {self._rows_quarantined_total}",
                "# HELP upi_anomalies_detected_total Total anomalies detected by reason code.",
                "# TYPE upi_anomalies_detected_total counter",
            ])
            for code, val in sorted(self._anomalies_total.items()):
                lines.append(f'upi_anomalies_detected_total{{code="{code}"}} {val}')
        return "\n".join(lines) + "\n"

    def reset(self) -> None:
        with self._lock:
            self._http_requests.clear()
            self._http_duration_sum.clear()
            self._http_duration_count.clear()
            self._http_errors.clear()
            self._anomalies_total.clear()
            self._batches_total = 0
            self._rows_processed_total = 0
            self._rows_quarantined_total = 0


METRICS = MetricsRegistry()
