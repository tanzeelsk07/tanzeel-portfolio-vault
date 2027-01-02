# Python SDK & CLI Guide

## Synchronous SDK
```python
from ue5_qa.generator import generate_frames
from ue5_qa.schemas import RegressionRequest, RubricGradeRequest
from ue5_qa.sdk import Ue5QaClient

client = Ue5QaClient("http://127.0.0.1:8007")
base = generate_frames(120, scenario="balanced", seed=1)
cand = generate_frames(120, scenario="regressed_candidate", seed=2)
gate = client.compare_regression(RegressionRequest(baseline_frames=base, candidate_frames=cand))
print(gate.gate, gate.summary)
print(client.grade_rubric(RubricGradeRequest(language="cpp", code="int x = 0;")).verdict)
client.close()
```

## Asynchronous SDK
```python
import asyncio
from ue5_qa.schemas import UefnAuditRequest
from ue5_qa.sdk import AsyncUe5QaClient

async def main() -> None:
    client = AsyncUe5QaClient("http://127.0.0.1:8007")
    report = await client.audit_uefn(UefnAuditRequest(tiers={"meshes": 28400, "textures": 22100}))
    print(report.gate, report.headroom_units)
    await client.aclose()

asyncio.run(main())
```

## CLI Subcommands
```bash
ue5-qa analyze-trace data/hitchy_trace.json --build-id combat-soak
ue5-qa compare data/baseline_trace.csv data/candidate_trace.csv
ue5-qa audit-uefn data/uefn_island_sample.json
ue5-qa grade ue5_plugin/CombatArchitecturePlugin/Source/CombatArchitecture/Public/CombatNetState.h
```
