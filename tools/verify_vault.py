#!/usr/bin/env python3
"""Full integrity auditor for tanzeel-portfolio-vault (51 demos, 51 repos, 51 ZIPs, 4 tools)."""
from __future__ import annotations
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
demos = sorted((ROOT / "demos").glob("*.html"))
repos = [p for p in (ROOT / "repos").iterdir() if p.is_dir()]
zips = sorted((ROOT / "downloads").glob("*.zip"))
tools = [p for p in (ROOT / "tools").iterdir() if p.is_dir() and (p / "index.html").exists()]

bad_zips = []
for zp in zips:
    with zipfile.ZipFile(zp) as zf:
        b = zf.testzip()
        if b:
            bad_zips.append((zp.name, b))

report = {
    "demos_html": len(demos),
    "blueprint_repos": len(repos),
    "download_zips": len(zips),
    "corrupt_zips": bad_zips,
    "production_tools": sorted(p.name for p in tools),
}
print(json.dumps(report, indent=2))
ok = len(demos) == 51 and len(repos) == 51 and len(zips) == 51 and not bad_zips and len(tools) == 4
raise SystemExit(0 if ok else 1)
