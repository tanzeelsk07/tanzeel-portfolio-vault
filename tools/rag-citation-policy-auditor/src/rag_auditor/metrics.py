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
        self._audits_by_lang: dict[tuple[str, str], int] = defaultdict(int)
        self._claims_by_verdict: dict[str, int] = defaultdict(int)
        self._policy_violations: dict[tuple[str, str], int] = defaultdict(int)

    def record_http(self, method: str, route: str, status_code: int, duration_s: float) -> None:
        with self._lock:
            self._http_requests[(method, route, str(status_code))] += 1
            self._http_duration_sum[(method, route)] += max(0.0, duration_s)
            self._http_duration_count[(method, route)] += 1
            if status_code >= 500:
                self._http_errors[(method, route)] += 1

    def record_audit(
        self,
        *,
        language: str,
        outcome: str,
        verdicts: list[str],
        violations: list[tuple[str, str]],
    ) -> None:
        with self._lock:
            self._audits_by_lang[(language, outcome)] += 1
            for v in verdicts:
                self._claims_by_verdict[v] += 1
            for pack_id, severity in violations:
                self._policy_violations[(pack_id, severity)] += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP auditor_http_requests_total Total HTTP requests handled.",
            "# TYPE auditor_http_requests_total counter",
        ]
        with self._lock:
            for (m, r, s), v in sorted(self._http_requests.items()):
                lines.append(f'auditor_http_requests_total{{method="{m}",route="{r}",status="{s}"}} {v}')
            lines.extend([
                "# HELP auditor_http_request_duration_seconds HTTP request latency summary.",
                "# TYPE auditor_http_request_duration_seconds summary",
            ])
            for (m, r), total in sorted(self._http_duration_sum.items()):
                cnt = self._http_duration_count[(m, r)]
                lines.append(f'auditor_http_request_duration_seconds_sum{{method="{m}",route="{r}"}} {total:.6f}')
                lines.append(f'auditor_http_request_duration_seconds_count{{method="{m}",route="{r}"}} {cnt}')
            lines.extend([
                "# HELP auditor_http_errors_total Total HTTP 5xx errors.",
                "# TYPE auditor_http_errors_total counter",
            ])
            for (m, r), v in sorted(self._http_errors.items()):
                lines.append(f'auditor_http_errors_total{{method="{m}",route="{r}"}} {v}')
            lines.extend([
                "# HELP auditor_runs_total Audit runs by language and compliance outcome.",
                "# TYPE auditor_runs_total counter",
            ])
            for (lang, out), v in sorted(self._audits_by_lang.items()):
                lines.append(f'auditor_runs_total{{language="{lang}",outcome="{out}"}} {v}')
            lines.extend([
                "# HELP auditor_claims_total Claims evaluated by verdict.",
                "# TYPE auditor_claims_total counter",
            ])
            for verdict, v in sorted(self._claims_by_verdict.items()):
                lines.append(f'auditor_claims_total{{verdict="{verdict}"}} {v}')
            lines.extend([
                "# HELP auditor_policy_violations_total Policy violations emitted by pack and severity.",
                "# TYPE auditor_policy_violations_total counter",
            ])
            for (pack_id, sev), v in sorted(self._policy_violations.items()):
                lines.append(f'auditor_policy_violations_total{{pack="{pack_id}",severity="{sev}"}} {v}')
        return "\n".join(lines) + "\n"

    def reset(self) -> None:
        with self._lock:
            self._http_requests.clear()
            self._http_duration_sum.clear()
            self._http_duration_count.clear()
            self._http_errors.clear()
            self._audits_by_lang.clear()
            self._claims_by_verdict.clear()
            self._policy_violations.clear()


METRICS = MetricsRegistry()
