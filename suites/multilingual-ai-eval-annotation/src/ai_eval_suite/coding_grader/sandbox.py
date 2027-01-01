"""Isolated subprocess test runner with strict timeout, sanitized env, and output caps."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

_MAX_OUTPUT_CHARS = 4000


def run_python_sandbox(
    code: str,
    test_code: str,
    *,
    timeout_s: float = 2.0,
) -> tuple[int | None, str, str, bool]:
    """Execute Python solution + unit assertions in an isolated temp directory with timeout."""
    safe_env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }
    with tempfile.TemporaryDirectory(prefix="ai_eval_sbx_") as tmpdir:
        script_path = Path(tmpdir) / "run_check.py"
        combined = f"{code}\n\n# --- Test Harness ---\n{test_code}\n"
        script_path.write_text(combined, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(script_path)],
                cwd=tmpdir,
                env=safe_env,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
            return (
                proc.returncode,
                proc.stdout[:_MAX_OUTPUT_CHARS],
                proc.stderr[:_MAX_OUTPUT_CHARS],
                False,
            )
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout if isinstance(exc.stdout, str) else ""
            err = f"Execution timed out after {timeout_s:.1f}s."
            return None, out[:_MAX_OUTPUT_CHARS], err, True
