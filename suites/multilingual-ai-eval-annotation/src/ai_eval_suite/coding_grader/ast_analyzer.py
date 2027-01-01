"""Python AST static analyzer plus lightweight rubric checks for SQL, JavaScript, and C++."""

from __future__ import annotations

import ast
import re

from ..schemas import CodeFinding

_DISALLOWED_IMPORTS = {"ctypes", "pty", "telnetlib", "pickle", "marshal"}
_DANGEROUS_CALLS = {"eval", "exec", "__import__", "compile"}


def _cyclomatic_complexity(tree: ast.AST) -> int:
    score = 1
    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.IfExp)):
            score += 1
        elif isinstance(node, ast.BoolOp):
            score += max(0, len(node.values) - 1)
        elif isinstance(node, ast.comprehension):
            score += 1 + len(node.ifs)
    return score


def _analyze_python_ast(code: str) -> tuple[bool, int, list[CodeFinding]]:
    findings: list[CodeFinding] = []
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        findings.append(
            CodeFinding(
                rule="syntax_error",
                severity="CRITICAL",
                line=int(exc.lineno or 1),
                message=f"Python syntax error: {exc.msg}",
                hint="Fix invalid syntax before running unit tests.",
            )
        )
        return False, 0, findings

    cc = _cyclomatic_complexity(tree)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for default in list(node.args.defaults) + [d for d in node.args.kw_defaults if d is not None]:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    findings.append(
                        CodeFinding(
                            rule="mutable_default_arg",
                            severity="HIGH",
                            line=node.lineno,
                            message=f"Function '{node.name}' uses a mutable default argument.",
                            hint="Default to None and initialize the container inside the function body.",
                        )
                    )
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(
                CodeFinding(
                    rule="bare_except",
                    severity="MEDIUM",
                    line=node.lineno,
                    message="Bare 'except:' catches BaseException including KeyboardInterrupt.",
                    hint="Catch specific exception types such as ValueError or OSError.",
                )
            )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in _DISALLOWED_IMPORTS:
                    findings.append(
                        CodeFinding(
                            rule="disallowed_import",
                            severity="HIGH",
                            line=node.lineno,
                            message=f"Unsafe or disallowed import '{root_mod}'.",
                            hint="Use safe standard library alternatives without arbitrary deserialization/FFI.",
                        )
                    )
        elif isinstance(node, ast.ImportFrom) and node.module:
            root_mod = node.module.split(".")[0]
            if root_mod in _DISALLOWED_IMPORTS:
                findings.append(
                    CodeFinding(
                        rule="disallowed_import",
                        severity="HIGH",
                        line=node.lineno,
                        message=f"Unsafe or disallowed import from '{root_mod}'.",
                        hint="Avoid unsafe serialization/FFI modules in generated code.",
                    )
                )
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in _DANGEROUS_CALLS:
                findings.append(
                    CodeFinding(
                        rule="dangerous_call",
                        severity="CRITICAL",
                        line=node.lineno,
                        message=f"Dangerous dynamic code call '{node.func.id}()'.",
                        hint="Replace dynamic evaluation with safe parsing (ast.literal_eval or explicit dispatch).",
                    )
                )
            if isinstance(node.func, ast.Attribute) and node.func.attr in ("Popen", "run", "call", "system"):
                if any(kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True for kw in node.keywords):
                    findings.append(
                        CodeFinding(
                            rule="subprocess_shell_true",
                            severity="CRITICAL",
                            line=node.lineno,
                            message="Subprocess invocation enables shell=True.",
                            hint="Pass an argument list with shell=False to prevent command injection.",
                        )
                    )
                if node.func.attr == "system":
                    findings.append(
                        CodeFinding(
                            rule="os_system_call",
                            severity="HIGH",
                            line=node.lineno,
                            message="Use of system() shell call.",
                            hint="Use subprocess.run([...], shell=False, check=True).",
                        )
                    )
    if cc > 10:
        findings.append(
            CodeFinding(
                rule="high_complexity",
                severity="MEDIUM",
                line=1,
                message=f"Cyclomatic complexity {cc} exceeds recommended threshold (10).",
                hint="Extract cohesive helper functions to simplify control flow.",
            )
        )
    return True, cc, findings


def _analyze_sql(code: str) -> list[CodeFinding]:
    findings: list[CodeFinding] = []
    statements = [s.strip() for s in code.split(";") if s.strip()]
    for stmt in statements:
        if re.search(r"\bSELECT\s+\*", stmt, re.I):
            findings.append(
                CodeFinding(rule="sql_select_star", severity="LOW", line=1, message="SELECT * couples queries to physical column order.", hint="Project explicit column names.")
            )
        if re.search(r"\b(DELETE|UPDATE)\b", stmt, re.I) and not re.search(r"\bWHERE\b", stmt, re.I):
            findings.append(
                CodeFinding(rule="sql_missing_where", severity="CRITICAL", line=1, message="DELETE/UPDATE missing WHERE clause.", hint="Add a bounded predicate to prevent full-table mutation.")
            )
        if re.search(r"(?:f['\"]|%s|\+\s*\w+)", stmt) and re.search(r"\bWHERE\b", stmt, re.I):
            findings.append(
                CodeFinding(rule="sql_string_concat", severity="HIGH", line=1, message="Possible interpolated SQL predicate.", hint="Use parameterized placeholders instead of string concatenation.")
            )
    return findings


def _analyze_js(code: str) -> list[CodeFinding]:
    findings: list[CodeFinding] = []
    if re.search(r"\beval\s*\(", code):
        findings.append(CodeFinding(rule="js_eval", severity="CRITICAL", line=1, message="eval() introduces code-injection risk.", hint="Parse structured data with JSON.parse()."))
    if "innerHTML" in code:
        findings.append(CodeFinding(rule="js_inner_html", severity="HIGH", line=1, message="Direct innerHTML assignment risks XSS.", hint="Use textContent or explicit DOM node creation."))
    if re.search(r"[^=!]==[^=]", code):
        findings.append(CodeFinding(rule="js_loose_equality", severity="LOW", line=1, message="Loose equality '==' performs implicit coercion.", hint="Prefer strict equality '==='."))
    return findings


def _analyze_cpp(code: str) -> list[CodeFinding]:
    findings: list[CodeFinding] = []
    if re.search(r"\bU[A-Z]\w*\s*\*\s*\w+\s*;", code) and "UPROPERTY" not in code:
        findings.append(
            CodeFinding(rule="ue5_raw_uobject_ptr", severity="HIGH", line=1, message="Raw UObject* member without UPROPERTY() risks GC dangling pointer.", hint="Use UPROPERTY() with TObjectPtr<T> or TWeakObjectPtr<T>.")
        )
    if "LoadSynchronous" in code:
        findings.append(
            CodeFinding(rule="ue5_sync_load", severity="MEDIUM", line=1, message="LoadSynchronous() can hitch the GameThread.", hint="Use FStreamableManager::RequestAsyncLoad with soft object pointers.")
        )
    if re.search(r"\bstrcpy\s*\(|\bsprintf\s*\(", code):
        findings.append(
            CodeFinding(rule="cpp_unsafe_c_string", severity="CRITICAL", line=1, message="Unbounded C string copy/format function.", hint="Use std::string, FString::Printf, or snprintf.")
        )
    return findings


def analyze_code_static(code: str, language: str = "python") -> tuple[bool, int, list[CodeFinding]]:
    lang = language.strip().lower()
    if lang == "python":
        return _analyze_python_ast(code)
    if lang == "sql":
        return True, 1, _analyze_sql(code)
    if lang in ("javascript", "js"):
        return True, 1, _analyze_js(code)
    if lang in ("cpp", "c++"):
        return True, 1, _analyze_cpp(code)
    return True, 1, [
        CodeFinding(rule="unsupported_lang_static", severity="LOW", line=1, message=f"Static rubric not specialized for '{language}'.", hint="Supported languages: python, sql, javascript, cpp.")
    ]
