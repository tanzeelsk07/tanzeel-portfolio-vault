"""Tests for Python AST analyzer, SQL/JS/C++ checks, hallucinated APIs, sandbox timeouts, and pass@k."""

from __future__ import annotations

from ai_eval_suite.coding_grader import compute_pass_at_k, grade_submission
from ai_eval_suite.schemas import CodeGradeRequest


def test_python_clean_and_sandbox_pass() -> None:
    rep = grade_submission(
        CodeGradeRequest(
            submission_id="ok1",
            language="python",
            code="def add(a: int, b: int) -> int:\n    return a + b\n",
            test_code="assert add(2, 3) == 5\n",
            run_sandbox=True,
        )
    )
    assert rep.passed and rep.syntax_valid and rep.sandbox_executed and rep.sandbox_exit_code == 0


def test_python_defects_timeout_and_hallucinated_apis() -> None:
    bad = grade_submission(
        CodeGradeRequest(
            submission_id="bad1",
            language="python",
            code=(
                "import pickle\nimport subprocess\nimport json\n"
                "def f(x=[]):\n"
                "    try:\n"
                "        d = json.safe_loads('{}')\n"
                "        subprocess.run('echo hi', shell=True)\n"
                "        return eval('1+1')\n"
                "    except:\n"
                "        return x\n"
            ),
        )
    )
    assert not bad.passed
    rules = {f.rule for f in bad.findings}
    assert {"disallowed_import", "mutable_default_arg", "dangerous_call", "bare_except", "subprocess_shell_true"}.issubset(rules)
    assert bad.hallucinated_apis

    syn = grade_submission(CodeGradeRequest(language="python", code="def broken(:\n  pass\n"))
    assert not syn.syntax_valid and not syn.passed

    tmo = grade_submission(
        CodeGradeRequest(
            language="python",
            code="while True:\n    pass\n",
            test_code="assert True\n",
            timeout_s=0.25,
            run_sandbox=True,
        )
    )
    assert tmo.timed_out and not tmo.passed


def test_sql_js_cpp_and_pass_at_k() -> None:
    sql_rep = grade_submission(CodeGradeRequest(language="sql", code="DELETE FROM orders WHERE id = %s;\nDELETE FROM users;\nSELECT * FROM logs;"))
    assert not sql_rep.passed
    assert any(f.rule == "sql_missing_where" for f in sql_rep.findings) or any(f.rule == "sql_string_concat" for f in sql_rep.findings)

    js_rep = grade_submission(CodeGradeRequest(language="javascript", code="el.innerHTML = eval('1'); if (a == b) {}"))
    assert not js_rep.passed and len(js_rep.findings) >= 3

    cpp_rep = grade_submission(
        CodeGradeRequest(
            language="cpp",
            code="class A { UMeshComponent* M; void F() { strcpy(a, b); S.LoadSynchronous(); } };",
        )
    )
    assert not cpp_rep.passed and len(cpp_rep.findings) >= 3

    other_rep = grade_submission(CodeGradeRequest(language="rust", code="fn main() {}"))
    assert other_rep.passed

    assert compute_pass_at_k(0, 0, 1) == 0.0
    assert compute_pass_at_k(10, 10, 3) == 1.0
    assert 0.0 < compute_pass_at_k(10, 2, 3) < 1.0
