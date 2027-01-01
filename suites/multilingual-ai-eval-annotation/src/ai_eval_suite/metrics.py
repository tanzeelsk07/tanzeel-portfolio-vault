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
        self._annotations_saved: dict[str, int] = defaultdict(int)
        self._code_grades: dict[str, int] = defaultdict(int)
        self._multilingual_audits: dict[str, int] = defaultdict(int)

    def record_http(self, method: str, route: str, status_code: int, duration_s: float) -> None:
        with self._lock:
            self._http_requests[(method, route, str(status_code))] += 1
            self._http_duration_sum[(method, route)] += max(0.0, duration_s)
            self._http_duration_count[(method, route)] += 1
            if status_code >= 500:
                self._http_errors[(method, route)] += 1

    def record_annotation(self, kind: str) -> None:
        with self._lock:
            self._annotations_saved[kind] += 1

    def record_code_grade(self, *, passed: bool) -> None:
        with self._lock:
            self._code_grades["passed" if passed else "failed"] += 1

    def record_multilingual(self, lang: str) -> None:
        with self._lock:
            self._multilingual_audits[lang] += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP ai_eval_http_requests_total Total HTTP requests handled.",
            "# TYPE ai_eval_http_requests_total counter",
        ]
        with self._lock:
            for (m, r, s), v in sorted(self._http_requests.items()):
                lines.append(f'ai_eval_http_requests_total{{method="{m}",route="{r}",status="{s}"}} {v}')
            lines.extend([
                "# HELP ai_eval_http_request_duration_seconds HTTP latency summary.",
                "# TYPE ai_eval_http_request_duration_seconds summary",
            ])
            for (m, r), total in sorted(self._http_duration_sum.items()):
                cnt = self._http_duration_count[(m, r)]
                lines.append(f'ai_eval_http_request_duration_seconds_sum{{method="{m}",route="{r}"}} {total:.6f}')
                lines.append(f'ai_eval_http_request_duration_seconds_count{{method="{m}",route="{r}"}} {cnt}')
            lines.extend([
                "# HELP ai_eval_http_errors_total Total HTTP 5xx errors.",
                "# TYPE ai_eval_http_errors_total counter",
            ])
            for (m, r), v in sorted(self._http_errors.items()):
                lines.append(f'ai_eval_http_errors_total{{method="{m}",route="{r}"}} {v}')
            lines.extend([
                "# HELP ai_eval_annotations_total Saved annotation records by kind.",
                "# TYPE ai_eval_annotations_total counter",
            ])
            for k, v in sorted(self._annotations_saved.items()):
                lines.append(f'ai_eval_annotations_total{{kind="{k}"}} {v}')
            lines.extend([
                "# HELP ai_eval_code_grades_total Coding-AI grading outcomes.",
                "# TYPE ai_eval_code_grades_total counter",
            ])
            for k, v in sorted(self._code_grades.items()):
                lines.append(f'ai_eval_code_grades_total{{outcome="{k}"}} {v}')
            lines.extend([
                "# HELP ai_eval_multilingual_audits_total Multilingual audits by detected language.",
                "# TYPE ai_eval_multilingual_audits_total counter",
            ])
            for lang, v in sorted(self._multilingual_audits.items()):
                lines.append(f'ai_eval_multilingual_audits_total{{lang="{lang}"}} {v}')
        return "\n".join(lines) + "\n"

    def reset(self) -> None:
        with self._lock:
            self._http_requests.clear()
            self._http_duration_sum.clear()
            self._http_duration_count.clear()
            self._http_errors.clear()
            self._annotations_saved.clear()
            self._code_grades.clear()
            self._multilingual_audits.clear()


METRICS = MetricsRegistry()
