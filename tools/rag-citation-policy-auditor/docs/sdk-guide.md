# Python SDK Guide

`rag_auditor.sdk` provides strictly typed synchronous (`AuditorClient`) and asynchronous (`AsyncAuditorClient`) clients backed by `httpx`.

```python
from rag_auditor.schemas import AuditRequest
from rag_auditor.sdk import AuditorClient

with AuditorClient(base_url="http://127.0.0.1:8003") as client:
    packs = client.list_policies()
    res = client.audit(
        AuditRequest(
            source_text="Clause 4.2: Refunds up to ₹5,000 are reviewed after inspection.",
            answer_text="Refunds up to ₹5,000 are reviewed after inspection [1].",
            policy_packs=[p["pack_id"] for p in packs],
        )
    )
    print(res.audit_id, res.summary.compliance_status)
    print(client.history(limit=5, language="en"))
    print(client.trends(days=30))
```

Non-2xx responses raise `rag_auditor.exceptions.SdkApiError` with `.http_status`. Pass `transport=httpx.ASGITransport(app=create_app())` for zero-socket integration testing.
