"""Tests for SQLite WAL AuditStore migrations, history/trends queries, and Markdown/HTML reports."""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_auditor.exceptions import AuditNotFoundError, StorageError
from rag_auditor.pipeline import run_audit
from rag_auditor.policies import PolicyEngine
from rag_auditor.reports import render_html, render_markdown
from rag_auditor.schemas import AuditRequest, LanguageCode
from rag_auditor.storage import AuditStore


class TestStorageAndReports:
    def test_sqlite_wal_persistence_history_and_trends(
        self, audit_store: AuditStore, policy_engine: PolicyEngine
    ) -> None:
        req = AuditRequest(
            source_text="Clause 4.2: Refunds up to ₹5,000 are reviewed after inspection.",
            answer_text="Refunds up to ₹5,000 are reviewed after inspection.",
            policy_packs=["enterprise_ai_grounding"],
            language=LanguageCode.EN,
            document_ref="doc-101",
            persist=True,
        )
        res = run_audit(req, policy_engine=policy_engine, store=audit_store)
        assert audit_store.count_runs() == 1
        loaded = audit_store.get_audit(res.audit_id)
        assert loaded.audit_id == res.audit_id
        assert loaded.summary.compliance_status == "PASS"

        # Idempotent re-save
        audit_store.save_audit(res)
        assert audit_store.count_runs() == 1

        hist = audit_store.list_history(limit=10, language="en", status="PASS")
        assert len(hist) == 1
        assert hist[0].document_ref == "doc-101"

        trends = audit_store.get_trends(days=7)
        assert trends
        assert trends[0].language == "en"
        assert trends[0].runs == 1

        md = render_markdown(res.model_dump())
        assert "RAG Citation & Policy Audit Report" in md
        assert "Compliance Status:" in md

        html_out = render_html(res.model_dump())
        assert "<!doctype html>" in html_out
        assert res.audit_id in html_out

        with pytest.raises(AuditNotFoundError):
            audit_store.get_audit("AUD-DOES-NOT-EXIST")

    def test_missing_migrations_dir_raises_storage_error(self, tmp_path: Path) -> None:
        with pytest.raises(StorageError):
            AuditStore(tmp_path / "x.db", tmp_path / "missing_migrations")
