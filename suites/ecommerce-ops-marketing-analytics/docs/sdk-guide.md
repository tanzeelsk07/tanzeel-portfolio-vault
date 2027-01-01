# Python SDK Guide

```python
from ecom_ops.schemas import AbTestRequest, TriageRequest, UnitEconomicsRequest
from ecom_ops.sdk import EcomOpsClient

with EcomOpsClient("http://127.0.0.1:8006") as client:
    tri = client.triage(TriageRequest(body="Refund reversal pending UTR", customer_tier="vip", order_value_inr=4200))
    ab = client.ab_test(AbTestRequest(control_visitors=5000, control_conversions=240, treatment_visitors=5050, treatment_conversions=310))
    ue = client.unit_economics(UnitEconomicsRequest(gross_revenue_inr=1000000, cogs_inr=440000, shipping_inr=88000, marketing_spend_inr=165000, new_customers=250))
    print(tri.intent, ab.bayes_prob_treatment_wins, ue.cm3_inr)
```
