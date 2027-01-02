#!/usr/bin/env python3
"""Generate data/projects/catalog.json and per-project read-only source snapshots.

Reads real files directly from the 7 standalone platforms/suites so `/repo?id=<slug>`
renders authentic file trees and syntax-highlighted source excerpts on Vercel even when
`.vercelignore` excludes `*.py`, tests, migrations, and infra files.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "projects"

# Authoritative metadata matching real verified outputs across Steps 2-8.
PROJECTS: list[dict[str, object]] = [
    {
        "slug": "upi",
        "kind": "Flagship Platform",
        "name": "UPI Expense Reconciler",
        "dir": "tools/upi-expense-reconciler",
        "workbench": "/workbenches/upi",
        "port": 8001,
        "version": "3.0.0",
        "size_mb": 1.1106,
        "files": 129,
        "loc": 40598,
        "coverage_pct": 96.01,
        "headline": "Multi-bank Indian fintech settlement reconciler with SQLite WAL, DuckDB analytics, FastAPI, SDK, and offline/live workbench.",
        "domains": [
            "Finance, Payments & Fintech",
            "Databases",
            "Data Quality & Analytics",
            "Web & API Development",
            "Software Engineering",
            "Software Testing & QA",
            "Cloud Computing & DevOps",
        ],
        "metrics": [
            {"label": "Throughput", "value": "7,614.8 rows/sec"},
            {"label": "F1 / MCC", "value": "1.0000 / 1.0000"},
            {"label": "Scale Plan", "value": "3.05M rows (enterprise)"},
        ],
        "sample_files": [
            "README.md",
            "reconciler.py",
            "pyproject.toml",
            "Dockerfile",
            "src/upi_reconciler/api/app.py",
        ],
    },
    {
        "slug": "json-healer",
        "kind": "Flagship Platform",
        "name": "JSON Schema Self-Healer",
        "dir": "tools/json-schema-self-healer",
        "workbench": "/workbenches/json-healer",
        "port": 8002,
        "version": "3.0.0",
        "size_mb": 1.0682,
        "files": 113,
        "loc": 26315,
        "coverage_pct": 94.24,
        "headline": "Fault-tolerant LLM JSON lexer/parser, Draft 2020-12 schema healer, RFC 6902 patch emitter, and coding-AI tool-call evaluator.",
        "domains": [
            "Generative AI & LLMs",
            "Coding AI Training",
            "AI Training & Evaluation",
            "Software Testing & QA",
            "Web & API Development",
            "Cloud Computing & DevOps",
        ],
        "metrics": [
            {"label": "Branch Cov", "value": "94.24%"},
            {"label": "Scale Plan", "value": "1.10M payloads (~1.3 GB)"},
            {"label": "Patch Spec", "value": "RFC 6902 + Draft 2020-12"},
        ],
        "sample_files": [
            "README.md",
            "healer.py",
            "pyproject.toml",
            "Dockerfile",
            "src/json_healer/api/app.py",
        ],
    },
    {
        "slug": "rag-auditor",
        "kind": "Flagship Platform",
        "name": "RAG Citation & Policy Auditor",
        "dir": "tools/rag-citation-policy-auditor",
        "workbench": "/workbenches/rag-auditor",
        "port": 8003,
        "version": "3.0.0",
        "size_mb": 1.0462,
        "files": 107,
        "loc": 22352,
        "coverage_pct": 95.88,
        "headline": "EN/HI/MR/Hinglish atomic claim verifier with Indian Consumer Rights, SaaS legal contract, and AI grounding YAML policy packs.",
        "domains": [
            "Generative AI & LLMs",
            "Legal, Contracts & Consumer Rights",
            "AI Training & Evaluation",
            "Multilingual NLP (EN / HI / MR)",
            "Databases",
            "Web & API Development",
            "Cloud Computing & DevOps",
        ],
        "metrics": [
            {"label": "Branch Cov", "value": "95.88%"},
            {"label": "Scripts", "value": "EN / HI / MR / Hinglish"},
            {"label": "Scale Plan", "value": "600K cases (~1.5 GB)"},
        ],
        "sample_files": [
            "README.md",
            "auditor.py",
            "pyproject.toml",
            "Dockerfile",
            "src/rag_auditor/api/app.py",
        ],
    },
    {
        "slug": "wcag-studio",
        "kind": "Flagship Platform",
        "name": "WCAG / APCA / OKLCH Token Studio",
        "dir": "tools/wcag-design-token-studio",
        "workbench": "/workbenches/wcag-studio",
        "port": 8004,
        "version": "3.0.0",
        "size_mb": 1.1188,
        "files": 104,
        "loc": 46987,
        "coverage_pct": 96.03,
        "headline": "Color-science accessibility engine (WCAG 2.1, APCA Lc, OKLCH auto-remediation, CVD simulation), W3C DTCG exporters, and UI gallery.",
        "domains": [
            "UI/UX Design & Accessibility",
            "Web & API Development",
            "Software Testing & QA",
            "Unreal Engine 5 & Game Development",
            "Cloud Computing & DevOps",
        ],
        "metrics": [
            {"label": "Throughput", "value": "1,680.1 pairs/sec"},
            {"label": "Remediated", "value": "76.89% overall (n=1,800)"},
            {"label": "Branch Cov", "value": "96.03%"},
        ],
        "sample_files": [
            "README.md",
            "wcag_audit.py",
            "pyproject.toml",
            "Dockerfile",
            "src/token_studio/api/app.py",
        ],
    },
    {
        "slug": "ai-eval",
        "kind": "Consolidated Suite",
        "name": "Multilingual AI Eval & Annotation Suite",
        "dir": "suites/multilingual-ai-eval-annotation",
        "workbench": "/workbenches/ai-eval",
        "port": 8005,
        "version": "3.0.0",
        "size_mb": 1.1147,
        "files": 108,
        "loc": 45105,
        "coverage_pct": 93.45,
        "headline": "RLHF Elo/Bradley-Terry leaderboard, Cohen/Fleiss/Krippendorff IAA, sandboxed Python AST coding grader, and EN/HI/MR CMI parity suite.",
        "domains": [
            "AI Training & Evaluation",
            "Coding AI Training",
            "Data Annotation",
            "Multilingual NLP (EN / HI / MR)",
            "Data Quality & Analytics",
            "Databases",
            "Web & API Development",
            "Software Testing & QA",
            "Cloud Computing & DevOps",
        ],
        "metrics": [
            {"label": "Drift / Grader F1", "value": "1.0000 / 1.0000"},
            {"label": "EN/HI/MR Parity", "value": "F1 0.8571 · MCC 0.7071"},
            {"label": "Scale Plan", "value": "4.0M rows (~1.91 GB)"},
        ],
        "sample_files": [
            "README.md",
            "pyproject.toml",
            "Dockerfile",
            "src/ai_eval_suite/annotation/iaa.py",
            "src/ai_eval_suite/annotation/leaderboard.py",
        ],
    },
    {
        "slug": "ecom-ops",
        "kind": "Consolidated Suite",
        "name": "E-Commerce Ops & Marketing Analytics",
        "dir": "suites/ecommerce-ops-marketing-analytics",
        "workbench": "/workbenches/ecom-ops",
        "port": 8006,
        "version": "3.0.0",
        "size_mb": 1.124,
        "files": 101,
        "loc": 45752,
        "coverage_pct": 95.33,
        "headline": "Support intent/SLA predictor, Consumer Rights refund & copy compliance auditor, DuckDB cohort/RFM warehouse, attribution & A/B/SRM engine.",
        "domains": [
            "Customer Support & E-Commerce",
            "Business & Marketing",
            "Legal, Contracts & Consumer Rights",
            "Databases",
            "Data Quality & Analytics",
            "Web & API Development",
            "Software Testing & QA",
            "Cloud Computing & DevOps",
        ],
        "metrics": [
            {"label": "Intent Macro-F1", "value": "0.9002"},
            {"label": "SLA F1 / SRM F1", "value": "0.8693 / 1.0000"},
            {"label": "Attr. Error", "value": "1.397e-09"},
        ],
        "sample_files": [
            "README.md",
            "pyproject.toml",
            "Dockerfile",
            "src/ecom_ops/marketing/attribution.py",
            "src/ecom_ops/api/app.py",
        ],
    },
    {
        "slug": "ue5-qa",
        "kind": "Consolidated Suite",
        "name": "UE5 & UEFN GameDev QA Framework",
        "dir": "suites/ue5-gamedev-qa-framework",
        "workbench": "/workbenches/ue5-qa",
        "port": 8007,
        "version": "3.0.0",
        "size_mb": 1.0142,
        "files": 123,
        "loc": 13326,
        "coverage_pct": 96.70,
        "headline": "Unreal Insights frame/hitch analyzer, build regression CI gate, UEFN 100K memory/audio auditor, C++/Verse rubric grader, and unified UE5.4 plugin.",
        "domains": [
            "Unreal Engine 5 & Game Development",
            "Coding AI Training",
            "Software Testing & QA",
            "Data Quality & Analytics",
            "Web & API Development",
            "Cloud Computing & DevOps",
        ],
        "metrics": [
            {"label": "Throughput", "value": "99,539.3 frames/sec"},
            {"label": "Rubric F1 / FPR", "value": "0.9091 / 0.0909"},
            {"label": "Scale Plan", "value": "10.5M rows (~1.75 GB)"},
        ],
        "sample_files": [
            "README.md",
            "src/ue5_qa/telemetry/analyzer.py",
            "src/ue5_qa/rubric_grader/grader.py",
            "ue5_plugin/CombatArchitecturePlugin/Source/CombatArchitecture/Public/CombatNetState.h",
            "ue5_plugin/CombatArchitecturePlugin/Shaders/EmberCurlNoise.hlsl",
            "uefn_verse/shop_transaction.verse",
        ],
    },
]

SKIP_PARTS = {".venv", "artifacts", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".hypothesis", "node_modules"}
MAX_SNIPPET_BYTES = 14_000


def detect_lang(rel_path: str) -> str:
    ext = Path(rel_path).suffix.lower()
    return {
        ".py": "python",
        ".md": "markdown",
        ".h": "cpp",
        ".cpp": "cpp",
        ".hlsl": "hlsl",
        ".verse": "verse",
        ".toml": "toml",
        ".json": "json",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".sql": "sql",
    }.get(ext, "text")


def collect_tree(project_dir: Path) -> list[str]:
    entries: list[str] = []
    for item in sorted(project_dir.rglob("*")):
        if not item.is_file():
            continue
        rel = item.relative_to(project_dir)
        if any(part in SKIP_PARTS for part in rel.parts):
            continue
        entries.append(rel.as_posix())
    return entries[:160]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    catalog_entries: list[dict[str, object]] = []

    for meta in PROJECTS:
        proj_dir = ROOT / str(meta["dir"])
        tree = collect_tree(proj_dir)
        snippets: list[dict[str, str]] = []
        for rel in list(meta["sample_files"]):  # type: ignore[arg-type]
            fp = proj_dir / str(rel)
            if not fp.is_file():
                continue
            raw = fp.read_text(encoding="utf-8", errors="replace")
            truncated = False
            if len(raw.encode("utf-8")) > MAX_SNIPPET_BYTES:
                raw = raw[:MAX_SNIPPET_BYTES] + "\n... (truncated preview — view full file on GitHub)"
                truncated = True
            snippets.append(
                {
                    "path": str(rel),
                    "language": detect_lang(str(rel)),
                    "content": raw,
                    "truncated": "true" if truncated else "false",
                }
            )

        snapshot = {**meta, "tree_count": len(tree), "tree": tree, "snippets": snippets}
        (OUT_DIR / f"{meta['slug']}.json").write_text(
            json.dumps(snapshot, indent=2) + "\n", encoding="utf-8"
        )
        summary = {k: v for k, v in meta.items() if k != "sample_files"}
        summary["tree_count"] = len(tree)
        catalog_entries.append(summary)

    (OUT_DIR / "catalog.json").write_text(
        json.dumps(
            {
                "version": "3.0.0",
                "total_projects": len(catalog_entries),
                "total_domains": 17,
                "projects": catalog_entries,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Generated data/projects/catalog.json and {len(catalog_entries)} project snapshots.")


if __name__ == "__main__":
    main()
