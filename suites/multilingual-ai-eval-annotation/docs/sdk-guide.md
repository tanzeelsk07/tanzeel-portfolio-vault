# Python SDK Guide

```python
from ai_eval_suite.schemas import CodeGradeRequest, IaaRequest, MultilingualAuditRequest
from ai_eval_suite.sdk import AiEvalClient

with AiEvalClient("http://127.0.0.1:8005") as client:
    iaa = client.compute_iaa(
        IaaRequest(ratings_matrix=[[5, 5, 4], [2, 2, 2], [4, 4, 4]], metric_mode="ordinal")
    )
    print(iaa.cohens_kappa_pairwise_mean, iaa.fleiss_kappa, iaa.krippendorff_alpha)

    grade = client.grade_code(CodeGradeRequest(language="python", code="def f(): return 42\n"))
    print(grade.passed, grade.score)

    ml = client.audit_multilingual(
        MultilingualAuditRequest(source_text="Refund in 5 days", target_text="५ दिनों में रिफंड")
    )
    print(ml.number_match, ml.parity_score)
```
