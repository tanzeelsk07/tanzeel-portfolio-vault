# Threat Model & Security Controls

| Threat | Mitigation | Location |
|---|---|---|
| Raw PII/secret leakage in logs & reports | `pii_leak` rule masks matched PAN/Aadhaar/API keys/Bearer tokens before persisting or returning violations | `src/rag_auditor/policies/engine.py` |
| XSS in HTML compliance report export | Strict `html.escape()` applied to every field, claim, ID, and violation string | `src/rag_auditor/reports/renderer.py` |
| SQL injection in history/trends API | 100% parameterized SQLite queries; validated enum/bound query parameters | `src/rag_auditor/storage/database.py` |
| Oversized HTTP request DoS | `ObservabilityMiddleware` rejects bodies exceeding 8 MiB with HTTP `413` | `src/rag_auditor/api/middleware.py` |
| Unsafe YAML deserialization | Loaded exclusively via `yaml.safe_load()` and validated with Pydantic v2 `extra="forbid"` | `src/rag_auditor/policies/engine.py` |
| Container privilege escalation | Non-root `auditor` user, dropped Linux capabilities, `allowPrivilegeEscalation: false` | `Dockerfile`, `infra/k8s/manifests.yaml` |
