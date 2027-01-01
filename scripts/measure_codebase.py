#!/usr/bin/env python3
"""Measure clean tracked source-code size (MB and LOC) per project.

Scans only text source/config extensions and excludes VCS, virtualenvs,
generated scale artifacts, caches, and binary files so every project can
be verified against the 1.0 MB - 5.0 MB zero-filler target.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ALLOWED_EXTS = {
    ".py",
    ".html",
    ".css",
    ".js",
    ".sql",
    ".yaml",
    ".yml",
    ".json",
    ".cpp",
    ".h",
    ".hlsl",
    ".ush",
    ".verse",
    ".md",
}
ALLOWED_NAMES = {"Dockerfile", "Makefile"}
EXCLUDED_DIRS = {
    ".git",
    "venv",
    ".venv",
    "artifacts",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".hypothesis",
    "node_modules",
    "dist",
    "build",
    "htmlcov",
}

TARGET_MIN_MB = 1.0
TARGET_MAX_MB = 5.0


@dataclass(frozen=True)
class ProjectMetrics:
    name: str
    path: str
    exists: bool
    files: int
    loc: int
    bytes: int
    size_mb: float
    in_target_range: bool


def is_clean_source(path: Path) -> bool:
    if any(part in EXCLUDED_DIRS for part in path.parts):
        return False
    if path.name in ALLOWED_NAMES:
        return True
    return path.suffix.lower() in ALLOWED_EXTS


def measure_dir(name: str, directory: Path) -> ProjectMetrics:
    if not directory.is_dir():
        return ProjectMetrics(
            name=name,
            path=directory.relative_to(ROOT).as_posix(),
            exists=False,
            files=0,
            loc=0,
            bytes=0,
            size_mb=0.0,
            in_target_range=False,
        )

    files = 0
    loc = 0
    total_bytes = 0
    for item in sorted(directory.rglob("*")):
        if not item.is_file() or not is_clean_source(item.relative_to(directory)):
            continue
        raw = item.read_bytes()
        files += 1
        total_bytes += len(raw)
        loc += raw.count(b"\n") + (1 if raw and not raw.endswith(b"\n") else 0)

    size_mb = total_bytes / (1024 * 1024)
    return ProjectMetrics(
        name=name,
        path=directory.relative_to(ROOT).as_posix(),
        exists=True,
        files=files,
        loc=loc,
        bytes=total_bytes,
        size_mb=round(size_mb, 4),
        in_target_range=TARGET_MIN_MB <= size_mb <= TARGET_MAX_MB,
    )


def discover_projects() -> list[tuple[str, Path]]:
    expected = [
        ("upi-expense-reconciler", ROOT / "tools" / "upi-expense-reconciler"),
        ("json-schema-self-healer", ROOT / "tools" / "json-schema-self-healer"),
        ("rag-citation-policy-auditor", ROOT / "tools" / "rag-citation-policy-auditor"),
        ("wcag-design-token-studio", ROOT / "tools" / "wcag-design-token-studio"),
        ("multilingual-ai-eval-annotation", ROOT / "suites" / "multilingual-ai-eval-annotation"),
        ("ecommerce-ops-marketing-analytics", ROOT / "suites" / "ecommerce-ops-marketing-analytics"),
        ("ue5-gamedev-qa-framework", ROOT / "suites" / "ue5-gamedev-qa-framework"),
    ]
    return expected


def format_table(rows: list[ProjectMetrics], root_vault: ProjectMetrics, legacy_repos: ProjectMetrics) -> str:
    header = f"{'PROJECT':36s} {'PATH':44s} {'FILES':>6s} {'LOC':>8s} {'SIZE (MB)':>10s}  STATUS"
    sep = "-" * len(header)
    lines = [header, sep]
    for r in rows:
        if not r.exists:
            status = "PENDING"
        elif r.in_target_range:
            status = "OK (1-5 MB)"
        elif r.size_mb < TARGET_MIN_MB:
            status = "BELOW 1.0 MB"
        else:
            status = "ABOVE 5.0 MB"
        lines.append(
            f"{r.name:36s} {r.path:44s} {r.files:6d} {r.loc:8d} {r.size_mb:10.4f}  {status}"
        )
    lines.append(sep)
    lines.append(
        f"{root_vault.name:36s} {root_vault.path:44s} {root_vault.files:6d} {root_vault.loc:8d} {root_vault.size_mb:10.4f}  TOTAL"
    )
    lines.append(
        f"{legacy_repos.name:36s} {legacy_repos.path:44s} {legacy_repos.files:6d} {legacy_repos.loc:8d} {legacy_repos.size_mb:10.4f}  LEGACY"
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Measure clean source code size (MB & LOC) per project.")
    parser.add_argument(
        "targets",
        nargs="*",
        help="Optional project path(s) relative to repo root to measure directly.",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any measured project falls outside 1.0 MB - 5.0 MB.",
    )
    args = parser.parse_args()

    if args.targets:
        projects = []
        for raw_target in args.targets:
            target_path = (ROOT / raw_target).resolve()
            projects.append(measure_dir(target_path.name, target_path))
    else:
        projects = [measure_dir(name, path) for name, path in discover_projects()]
    root_vault = measure_dir("tanzeel-portfolio-vault (all)", ROOT)
    legacy_repos = measure_dir("repos/* (legacy blueprints)", ROOT / "repos")

    if args.json:
        payload = {
            "target_min_mb": TARGET_MIN_MB,
            "target_max_mb": TARGET_MAX_MB,
            "projects": [asdict(p) for p in projects],
            "root_total": asdict(root_vault),
            "legacy_repos": asdict(legacy_repos),
        }
        print(json.dumps(payload, indent=2))
    else:
        print(format_table(projects, root_vault, legacy_repos))

    if args.strict and any(p.exists and not p.in_target_range for p in projects):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
