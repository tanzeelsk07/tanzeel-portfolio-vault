# Python SDK Guide (`upi_reconciler.sdk`)

Both synchronous (`ReconcilerClient`) and asynchronous (`AsyncReconcilerClient`) typed `httpx` clients are bundled directly inside `src/upi_reconciler/sdk/`.

## Synchronous Example
```python
from datetime import datetime
from upi_reconciler.schemas import (
    NormalizedBankRecord,
    NormalizedUpiRecord,
    ReconciliationBatchRequest,
)
from upi_reconciler.sdk import ReconcilerClient

req = ReconciliationBatchRequest(
    batch_label="oct-2026-closing",
    upi_rows=[
        NormalizedUpiRecord(
            tx_id="U1",
            ref_id="610000001001",
            tx_date=datetime(2026, 10, 2, 9, 15),
            merchant="FreshMart Grocery",
            category="Groceries",
            amount=842.50,
            institution="phonepe",
        )
    ],
    bank_rows=[
        NormalizedBankRecord(
            bank_id="B1",
            ref_id="610000001001",
            tx_date=datetime(2026, 10, 2, 10, 5),
            status="SETTLED",
            amount=842.50,
            institution="hdfc",
        )
    ],
)

with ReconcilerClient("http://127.0.0.1:8001") as client:
    report = client.reconcile_batch(req)
    print(report.batch_id, report.summary.match_rate)
    csv_export = client.export_report(report.batch_id, fmt="csv")
```

## Asynchronous Example
```python
import asyncio
from upi_reconciler.sdk import AsyncReconcilerClient

async def main() -> None:
    async with AsyncReconcilerClient("http://127.0.0.1:8001") as client:
        print(await client.health())
        print(await client.analytics_cashflow())

asyncio.run(main())
```
