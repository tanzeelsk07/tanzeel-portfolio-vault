# Python SDK Guide

Both synchronous (`TokenStudioClient`) and asynchronous (`AsyncTokenStudioClient`) clients validate responses against the same Pydantic v2 models as the server.

```python
from token_studio.schemas import ExportFormat, UxAuditRequest
from token_studio.sdk import TokenStudioClient

with TokenStudioClient("http://127.0.0.1:8004") as client:
    rem = client.remediate("#7a6445", "#0c131d", target_wcag=4.5, target_apca=60.0)
    print(rem.fg_after, rem.wcag_after, rem.apca_after, rem.strategy)

    exported = client.export(
        {"bg-panel": "#0c131d", "accent-brass": rem.fg_after},
        ExportFormat.UNREAL_JSON,
    )
    print(exported.output)

    ux = client.audit_ux(UxAuditRequest(focus_ring_fg="#5ce1e6", focus_ring_bg="#0c131d"))
    assert ux.passed
```
