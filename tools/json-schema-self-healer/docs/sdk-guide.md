# Python SDK Guide

`json_healer.sdk` provides strictly typed synchronous (`HealerClient`) and asynchronous (`AsyncHealerClient`) wrappers backed by `httpx`.

## Synchronous Client

```python
from json_healer.sdk import HealerClient
from json_healer.schemas import CodingEvalBatchRequest, CodingEvalSampleSchema, HealingPolicy

with HealerClient(base_url="http://127.0.0.1:8002", timeout=10.0) as client:
    health = client.health()
    presets = client.list_presets()

    res = client.heal(
        raw="```json\n{tool: 'verify_gc_ref', severity: 'HIGH', line: 0x18, fix: 'Use TWeakObjectPtr'}\n```",
        schema=presets["defect_report"],
        policy=HealingPolicy.STRICT,
    )
    assert res.ok
    print(res.status, res.confidence, res.parsed)

    batch = client.heal_batch(
        payloads=['{"tool":"lint","severity":"LOW","line":1,"fix":"ok"}', "plain refusal"],
        schema=presets["defect_report"],
    )
    print(batch.valid, batch.unrecoverable)

    eval_out = client.eval_coding(
        CodingEvalBatchRequest(
            k_values=[1, 3],
            samples=[
                CodingEvalSampleSchema(
                    sample_id="EX-1",
                    preset="defect_report",
                    taxonomy="markdown_fence",
                    policy=HealingPolicy.PERMISSIVE,
                    candidates=[res.repaired_text, "no json", "{tool: 'lint', severity: 'LOW', line: 2, fix: 'ok'}"],
                )
            ],
        )
    )
    print(eval_out.overall_pass_at_k)
```

## Asynchronous Client

```python
import asyncio
from json_healer.sdk import AsyncHealerClient
from json_healer.schemas import HealingPolicy

async def main() -> None:
    async with AsyncHealerClient(base_url="http://127.0.0.1:8002") as client:
        res = await client.heal(
            raw="{tol: 'scan_sql_nulls', severity: 'CRITCAL', line: '9', fix: 'Bind param'}",
            policy=HealingPolicy.PERMISSIVE,
        )
        print(res.model_dump())

asyncio.run(main())
```

## Error Handling

Non-2xx responses raise `json_healer.exceptions.SdkApiError` with `.http_status` and the server's `detail` message attached. For in-process testing, pass `transport=httpx.ASGITransport(app=create_app())`.
