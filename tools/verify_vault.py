#!/usr/bin/env python3
"""Integrity auditor for the 7-project, 17-domain Vercel-ready engineering vault."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import measure_codebase  # noqa: E402

EXPECTED_PROJECTS = [
    ("upi", "tools/upi-expense-reconciler", 8001),
    ("json-healer", "tools/json-schema-self-healer", 8002),
    ("rag-auditor", "tools/rag-citation-policy-auditor", 8003),
    ("wcag-studio", "tools/wcag-design-token-studio", 8004),
    ("ai-eval", "suites/multilingual-ai-eval-annotation", 8005),
    ("ecom-ops", "suites/ecommerce-ops-marketing-analytics", 8006),
    ("ue5-qa", "suites/ue5-gamedev-qa-framework", 8007),
]

REQUIRED_ROOT_FILES = [
    "index.html",
    "repo.html",
    "resume.html",
    "404.html",
    "styles.css",
    "app.js",
    "config.js",
    "vercel.json",
    ".vercelignore",
    "robots.txt",
    "sitemap.xml",
    "scripts/build_vercel.mjs",
    "data/projects/catalog.json",
]

FORBIDDEN_STANDALONE_RE = re.compile(r"portfolio|tanzeel-portfolio-vault|showcase", re.IGNORECASE)
STALE_PATH_RE = re.compile(r'(?:href|src)="(?:/)?(?:demos|repos|downloads)/|tanzeel-portfolio-vault/(?:tools|suites)/')
SKIP_DIRS = {".venv", "artifacts", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".hypothesis", "node_modules"}
TEXT_EXTS = {".py", ".html", ".css", ".js", ".md", ".yaml", ".yml", ".json", ".toml", ".sql", ".cpp", ".h", ".hlsl", ".verse"}


def main() -> int:
    errors: list[str] = []

    # 1. Legacy directories must remain removed.
    for legacy in ("demos", "repos", "downloads"):
        if (ROOT / legacy).exists():
            errors.append(f"Legacy directory still present: {legacy}/")

    # 2. Required root Vercel/frontend files.
    for rel in REQUIRED_ROOT_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"Missing required root file: {rel}")

    # 3. Validate vercel.json JSON syntax and all 7 workbench rewrites.
    vercel_cfg = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    rewrite_sources = {item["source"] for item in vercel_cfg.get("rewrites", [])}
    for slug, _, _ in EXPECTED_PROJECTS:
        if f"/workbenches/{slug}" not in rewrite_sources:
            errors.append(f"Missing vercel.json rewrite for /workbenches/{slug}")
    if not vercel_cfg.get("cleanUrls"):
        errors.append("vercel.json must enable cleanUrls: true")
    if vercel_cfg.get("trailingSlash") is not False:
        errors.append("vercel.json must set trailingSlash: false")

    # 4. Validate all 7 projects + clean size range + standalone product wording.
    project_results: list[dict[str, object]] = []
    forbidden_hits: list[str] = []
    for slug, rel_dir, port in EXPECTED_PROJECTS:
        pdir = ROOT / rel_dir
        required_sub = ["index.html", "README.md", "Dockerfile", "openapi/openapi.json", "src", "tests"]
        missing = [sub for sub in required_sub if not (pdir / sub).exists()]
        if missing:
            errors.append(f"{rel_dir} missing: {missing}")

        metrics = measure_codebase.measure_dir(slug, pdir)
        if not metrics.in_target_range:
            errors.append(f"{rel_dir} size {metrics.size_mb:.4f} MB outside 1.0–5.0 MB")

        for item in pdir.rglob("*"):
            if not item.is_file():
                continue
            rel_parts = item.relative_to(pdir).parts
            if any(part in SKIP_DIRS for part in rel_parts):
                continue
            if item.suffix.lower() not in TEXT_EXTS:
                continue
            text = item.read_text(encoding="utf-8", errors="ignore")
            if FORBIDDEN_STANDALONE_RE.search(text):
                forbidden_hits.append(item.relative_to(ROOT).as_posix())

        project_results.append(
            {
                "slug": slug,
                "path": rel_dir,
                "port": port,
                "size_mb": metrics.size_mb,
                "files": metrics.files,
                "loc": metrics.loc,
                "in_target_range": metrics.in_target_range,
            }
        )

    if forbidden_hits:
        errors.append(f"Standalone wording violation(s): {forbidden_hits[:10]}")

    # 5. Check root HTML/JS files for stale demos/repos/downloads or GitHub Pages subpaths.
    stale_hits: list[str] = []
    for name in ("index.html", "repo.html", "resume.html", "404.html", "app.js"):
        fp = ROOT / name
        if fp.is_file() and STALE_PATH_RE.search(fp.read_text(encoding="utf-8")):
            stale_hits.append(name)
    if stale_hits:
        errors.append(f"Stale path reference(s) found in: {stale_hits}")

    # 6. Validate catalog.json matches expected 7 projects.
    catalog = json.loads((ROOT / "data/projects/catalog.json").read_text(encoding="utf-8"))
    if len(catalog.get("projects", [])) != 7:
        errors.append(f"catalog.json has {len(catalog.get('projects', []))} projects, expected 7")

    report = {
        "ok": len(errors) == 0,
        "projects_verified": len(project_results),
        "legacy_dirs_removed": all(not (ROOT / d).exists() for d in ("demos", "repos", "downloads")),
        "forbidden_standalone_hits": len(forbidden_hits),
        "stale_root_refs": stale_hits,
        "projects": project_results,
        "errors": errors,
    }
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
