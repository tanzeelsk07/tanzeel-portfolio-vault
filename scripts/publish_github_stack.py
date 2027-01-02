#!/usr/bin/env python3
"""Safe GitHub publisher for tanzeelsk07 (9 repos: profile + hub + 7 standalone products).

Defaults strictly to --dry-run. No remote mutations occur without explicit --execute.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "github-stack" / "repos-manifest.json"
MAX_ASSET_BYTES = int(1.8 * 1024 * 1024 * 1024)  # 1.8 GiB safe cap under GitHub's 2 GiB limit
EXCLUDED_COPY_DIRS = {
    ".git",
    ".venv",
    "artifacts",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".hypothesis",
    "dist",
    "build",
    "htmlcov",
}


def run_cmd(cmd: list[str], *, cwd: Path | None = None, execute: bool = False, allow_fail: bool = False) -> tuple[int, str, str]:
    pretty = " ".join(cmd)
    if not execute:
        print(f"[DRY-RUN] (cwd={cwd or ROOT}) $ {pretty}")
        return (0, "", "")
    res = subprocess.run(cmd, cwd=cwd, check=False, text=True, capture_output=True)
    if res.returncode != 0:
        detail = (res.stderr or res.stdout or "").strip()
        if allow_fail:
            print(f"[WARN] Command exited {res.returncode}: {pretty}\n       {detail}")
            return (res.returncode, res.stdout.strip(), res.stderr.strip())
        print(f"[ERROR] Command exited {res.returncode}: {pretty}\n        {detail}")
        raise subprocess.CalledProcessError(res.returncode, cmd, output=res.stdout, stderr=res.stderr)
    return (0, res.stdout.strip(), res.stderr.strip())


def update_vercel_urls(base_url: str, manifest: dict[str, object], execute: bool) -> None:
    clean_base = base_url.rstrip("/")
    print(f"[PLAN] Vercel base URL: {clean_base}")
    for repo in manifest["repos"]:  # type: ignore[attr-defined]
        if repo.get("kind") != "standalone":
            continue
        readme = ROOT / str(repo["source_dir"]) / "README.md"
        if not readme.is_file():
            continue
        slug = str(repo["slug"])
        target_url = f"{clean_base}/workbenches/{slug}"
        if execute:
            text = readme.read_text(encoding="utf-8")
            updated = re.sub(
                r"https://[^\s)]+/workbenches/" + re.escape(slug),
                target_url,
                text,
            )
            if updated != text:
                readme.write_text(updated, encoding="utf-8")
        else:
            print(f"[DRY-RUN] Would set Live Workbench badge in {readme.relative_to(ROOT)} -> {target_url}")


def audit_existing(owner: str, expected_names: set[str]) -> int:
    print(f"[AUDIT] Listing repositories on github.com/{owner} (read-only)...")
    try:
        res = subprocess.run(
            ["gh", "repo", "list", owner, "--limit", "100", "--json", "name,isPrivate,isArchived,description"],
            check=True,
            text=True,
            capture_output=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"[AUDIT] Could not query GitHub CLI ({exc}). Ensure `gh auth status` is active.")
        return 1
    existing = json.loads(res.stdout or "[]")
    unlisted = [r for r in existing if r["name"] not in expected_names]
    print(f"Found {len(existing)} remote repos; {len(unlisted)} unlisted/legacy candidate(s):")
    for r in unlisted:
        print(f"  - {owner}/{r['name']} (private={r['isPrivate']}, archived={r['isArchived']})")
    return 0


def copy_clean_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.rglob("*"):
        rel = item.relative_to(src)
        if any(part in EXCLUDED_COPY_DIRS for part in rel.parts):
            continue
        if item.name == ".coverage":
            continue
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif item.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def split_archive(archive: Path, max_bytes: int = MAX_ASSET_BYTES) -> list[Path]:
    if archive.stat().st_size <= max_bytes:
        return [archive]
    parts: list[Path] = []
    idx = 1
    with archive.open("rb") as src:
        while data := src.read(max_bytes):
            part = archive.with_name(f"{archive.stem.replace('.tar', '')}.part{idx:02d}.tar.gz")
            part.write_bytes(data)
            parts.append(part)
            idx += 1
    archive.unlink()
    return parts


def publish_release(owner: str, repo: dict[str, object], profile: str, tag: str, execute: bool) -> None:
    name = str(repo["name"])
    proj_dir = ROOT / str(repo["source_dir"])
    builder = proj_dir / "scripts" / "build_scale_artifacts.py"
    if not builder.is_file():
        return
    if not execute:
        print(
            f"[DRY-RUN] Release {owner}/{name}@{tag}: build --profile {profile}, tar.gz, "
            f"split >1.8 GiB into .partNN.tar.gz, write SHA256SUMS.txt, upload via `gh release create`"
        )
        return
    run_cmd(["python3", str(builder), "--profile", profile], cwd=proj_dir, execute=True)
    artifacts_dir = proj_dir / "artifacts" / "scale"
    archive = proj_dir / "artifacts" / f"{name}-{profile}-{tag}.tar.gz"
    with tarfile.open(archive, "w:gz") as tf:
        tf.add(artifacts_dir, arcname=f"{name}-{profile}")
    assets = split_archive(archive)
    sums = proj_dir / "artifacts" / "SHA256SUMS.txt"
    sums.write_text("".join(f"{sha256_file(a)}  {a.name}\n" for a in assets), encoding="utf-8")
    run_cmd(
        [
            "gh",
            "release",
            "create",
            tag,
            *[str(a) for a in assets],
            str(sums),
            "--repo",
            f"{owner}/{name}",
            "--title",
            f"{name} {tag} ({profile} scale dataset)",
            "--notes",
            f"Deterministic {profile} scale artifacts with SHA256SUMS.txt verification.",
        ],
        execute=True,
    )


def repo_exists(full_name: str) -> bool:
    res = subprocess.run(
        ["gh", "repo", "view", full_name, "--json", "name"],
        check=False,
        text=True,
        capture_output=True,
    )
    return res.returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Safely publish all 9 tanzeelsk07 GitHub repositories.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True, help="Print planned commands only (default).")
    mode.add_argument("--execute", action="store_true", help="Actually create/edit/push repositories via gh + git.")
    parser.add_argument("--vercel-url", default=None, help="Override vercel_base_url before publishing.")
    parser.add_argument("--audit-existing", action="store_true", help="Read-only listing of legacy/unlisted GitHub repos.")
    parser.add_argument("--publish-releases", action="store_true", help="Build and upload v1.0.0 scale dataset releases.")
    parser.add_argument("--profile", choices=["standard", "enterprise"], default="standard")
    args = parser.parse_args()

    execute = bool(args.execute)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    owner = str(manifest["owner"])
    base_url = (args.vercel_url or str(manifest["vercel_base_url"])).rstrip("/")
    release_tag = str(manifest.get("release_tag", "v1.0.0"))
    repos: list[dict[str, object]] = list(manifest["repos"])

    if args.audit_existing:
        return audit_existing(owner, {str(r["name"]) for r in repos})

    print(f"=== tanzeelsk07 GitHub Stack Publisher ({'EXECUTE' if execute else 'DRY-RUN'}) ===")
    if args.vercel_url:
        update_vercel_urls(base_url, manifest, execute)

    results: list[dict[str, str]] = []
    for repo in repos:
        name = str(repo["name"])
        full = f"{owner}/{name}"
        desc = str(repo["description"])
        hp = f"{base_url}{repo.get('homepage_path', '')}"
        topics = [str(t) for t in repo.get("topics", [])]  # type: ignore[attr-defined]
        src_dir = ROOT / str(repo["source_dir"])

        exists = repo_exists(full) if execute else False
        print(f"\n--- {full} ({repo['kind']}, exists={exists}) ---")
        create_status = "existed"
        if not exists:
            rc_c, _, _ = run_cmd(
                ["gh", "repo", "create", full, "--public", "--description", desc, "--homepage", hp],
                execute=execute,
                allow_fail=True,
            )
            create_status = "created" if rc_c == 0 else f"create_failed({rc_c})"
            if execute and rc_c == 0:
                time.sleep(1.5)
        else:
            print(f"[SKIP] {full} already exists — skipping `gh repo create`.")

        edit_status = "dry-run"
        rc_e, _, _ = run_cmd(
            [
                "gh",
                "repo",
                "edit",
                full,
                "--description",
                desc,
                "--homepage",
                hp,
                "--enable-issues",
                "--enable-wiki=false",
                "--enable-projects=false",
                "--delete-branch-on-merge",
                *[arg for t in topics for arg in ("--add-topic", t)],
            ],
            execute=execute,
            allow_fail=True,
        )
        if execute:
            if rc_e == 0:
                edit_status = "ok"
            else:
                # Try setting topics via REST PUT in case only repo settings flags were restricted
                topic_args = [arg for t in topics for arg in ("-f", f"names[]={t}")]
                rc_t, _, _ = run_cmd(
                    ["gh", "api", "-X", "PUT", f"repos/{full}/topics", *topic_args],
                    execute=True,
                    allow_fail=True,
                )
                edit_status = f"warn_edit({rc_e})_topics({'ok' if rc_t == 0 else f'fail:{rc_t}'})"

        push_status = "hub-existing"
        if repo["kind"] != "hub":
            if execute:
                with tempfile.TemporaryDirectory() as tmp:
                    stage = Path(tmp) / name
                    copy_clean_tree(src_dir, stage)
                    run_cmd(["git", "init", "-b", "main"], cwd=stage, execute=True)
                    run_cmd(["git", "config", "user.name", "Shaikh Tanzeel Hussain"], cwd=stage, execute=True)
                    run_cmd(["git", "config", "user.email", "shaikhtanzeel21@gmail.com"], cwd=stage, execute=True)
                    run_cmd(["git", "add", "-A"], cwd=stage, execute=True)
                    run_cmd(["git", "commit", "-m", f"feat: clean standalone release of {name} v3.0.0"], cwd=stage, execute=True)
                    run_cmd(["git", "remote", "add", "origin", f"https://github.com/{full}.git"], cwd=stage, execute=True)
                    rc_p, _, _ = run_cmd(
                        ["git", "push", "--force", "-u", "origin", "main"],
                        cwd=stage,
                        execute=True,
                        allow_fail=True,
                    )
                    push_status = "pushed" if rc_p == 0 else f"push_failed({rc_p})"
            else:
                print(f"[DRY-RUN] Stage clean copy of {src_dir.relative_to(ROOT)} (excluding .venv/artifacts/caches) -> git push --force origin main ({full})")
                push_status = "dry-run"

        if args.publish_releases and repo["kind"] == "standalone":
            publish_release(owner, repo, args.profile, release_tag, execute)

        results.append({"repo": full, "create": create_status, "edit": edit_status, "push": push_status})

    if execute:
        print("\n=== PUBLISH SUMMARY ===")
        for item in results:
            print(f"  {item['repo']}: create={item['create']}, edit={item['edit']}, push={item['push']}")
        failed_pushes = [i for i in results if i["push"].startswith("push_failed") or i["create"].startswith("create_failed")]
        if failed_pushes:
            return 1
    else:
        print("\nDry-run complete. Re-run with `--execute` after reviewing every planned action.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
