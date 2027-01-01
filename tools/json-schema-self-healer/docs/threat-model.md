# Threat Model & Security Controls

## Assets & Trust Boundaries

Inputs (`raw` LLM output strings and caller-supplied `schema` objects) are **untrusted**. The service executes zero `eval()`, `exec()`, `pickle`, or shell commands, and makes zero outbound network calls during healing or validation.

## Mitigations

| Threat | Mitigation | Location |
|---|---|---|
| **SSRF via remote `$ref`** | External `$ref` URIs are unconditionally rejected (`SchemaResolutionError`, HTTP `400`). Only local `#` fragments resolve. | `src/json_healer/schema_healer/refs.py` |
| **Circular `$ref` recursion DoS** | Immutable `seen: frozenset[str]` cycle guard breaks loops deterministically. | `src/json_healer/schema_healer/refs.py` |
| **Deep JSON nesting bomb** | Recursive-descent parser enforces `max_depth` (`64` default, bounded `4..256`). | `src/json_healer/parser/parser.py` |
| **Oversized HTTP body OOM** | `ObservabilityMiddleware` rejects `Content-Length` above cap with HTTP `413` before deserialization. | `src/json_healer/api/middleware.py` |
| **ReDoS on arbitrary `pattern`** | Pattern matching executes only on caller-provided schemas; operators should restrict untrusted public schema uploads or run behind CPU quotas (`500m` K8s limit). | `infra/k8s/manifests.yaml` |
| **Silent data corruption** | Default `strict` policy forbids type coercion, key renaming, and enum rewriting. Unrecoverable inputs always return `ok=false`, `confidence=0.0`. | `src/json_healer/pipeline.py` |
| **Container privilege escalation** | Multi-stage image runs as unprivileged `healer` user with `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, and `capabilities.drop: ["ALL"]`. | `Dockerfile`, `infra/k8s/manifests.yaml` |
| **Non-finite JSON injection (`NaN`/`Infinity`)** | Serialized strictly with `allow_nan=False` so downstream RFC 8259 parsers never crash. | `src/json_healer/pipeline.py` |

## Reporting Vulnerabilities

See [`../SECURITY.md`](../SECURITY.md).
