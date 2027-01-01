"""Smoke tests verifying committed data/ fixtures (< 1 MB), regression cases, and root wrapper."""

from __future__ import annotations

import json
from pathlib import Path

from auditor import format_markdown, split_sentences
from rag_auditor.exceptions import AuditorError
from rag_auditor.generator import LANGUAGES, SCENARIOS, generate_multilingual_suite
from rag_auditor.pipeline import run_audit
from rag_auditor.policies import PolicyEngine
from rag_auditor.schemas import AuditRequest, LanguageCode

ROOT = Path(__file__).resolve().parents[1]


def test_committed_data_under_1mb_and_regression_suite(policy_engine: PolicyEngine) -> None:
    data_dir = ROOT / "data"
    assert data_dir.is_dir()
    files = [p for p in data_dir.iterdir() if p.is_file() and not p.name.startswith(".")]
    total_bytes = sum(p.stat().st_size for p in files)
    assert total_bytes < 1024 * 1024, f"data/ exceeded 1 MB: {total_bytes}"

    reg = json.loads((data_dir / "legal_regression_suite.json").read_text(encoding="utf-8"))
    for case in reg["cases"]:
        res = run_audit(
            AuditRequest(
                source_text=case["source_text"],
                answer_text=case["answer_text"],
                policy_packs=case["policy_packs"],
                language=LanguageCode(case["language"]),
                persist=False,
            ),
            policy_engine=policy_engine,
            record_metrics=False,
        )
        assert res.summary.compliance_status == case["expect_status"], f"{case['id']}: {res.summary}"

    bench = json.loads((data_dir / "multilingual_benchmark.json").read_text(encoding="utf-8"))
    assert bench["total_cases"] >= 400
    assert set(bench["languages"]) == {lg.value for lg in LANGUAGES}

    clause_doc = json.loads((data_dir / "saas_and_consumer_clauses.json").read_text(encoding="utf-8"))
    assert clause_doc["total"] >= 100
    for item in clause_doc["clauses"][:8]:
        out = run_audit(
            AuditRequest(
                source_text=item["source_text"],
                answer_text=item["answer_text"],
                policy_packs=[item["policy_pack"]],
                persist=False,
            ),
            policy_engine=policy_engine,
            record_metrics=False,
        )
        assert out.summary.compliance_status == item["expected_status"], item["clause_id"]


def test_generator_and_root_wrapper_helpers() -> None:
    cases = generate_multilingual_suite(per_lang_per_scenario=2, seed=7)
    assert len(cases) == 2 * len(LANGUAGES) * len(SCENARIOS)
    assert len(split_sentences("First sentence here. Second sentence here।")) == 2
    md = format_markdown(
        {
            "summary": {"total_claims": 1, "supported": 1, "flagged": 0, "grounded_pct": 100.0},
            "claims": [{"index": 1, "verdict": "SUPPORTED", "overlap": 1.0, "claim": "ok", "reason": "ok"}],
        }
    )
    assert "SUPPORTED" in md
    err = AuditorError("x", error_code="E_TEST", http_status=418)
    assert err.error_code == "E_TEST"
    assert err.http_status == 418
