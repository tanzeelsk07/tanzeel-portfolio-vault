# Coding-AI Submission Grader

1. **Python AST Static Analyzer:** Measures cyclomatic complexity and detects syntax errors, mutable default arguments, bare `except:`, disallowed imports (`ctypes`, `pickle`, `marshal`, `pty`, `telnetlib`), dynamic `eval`/`exec`/`compile`/`__import__`, `subprocess(..., shell=True)`, and `os.system`.
2. **Multi-Language Static Rubrics:** Checks SQL (`SELECT *`, missing `WHERE`, string interpolation), JavaScript (`eval`, `innerHTML`, `==`), and UE5 C++ (raw `UObject*` without `UPROPERTY()`, `LoadSynchronous()`, `strcpy`/`sprintf`).
3. **Hallucinated API Scanner:** Flags invented UE5 (`UActorComponent::SetAutoGCProtected`, etc.) and Python stdlib symbols (`json.safe_loads`, `list.push`, etc.).
4. **Isolated Subprocess Runner:** Runs Python solution + assertions inside a fresh temp directory with `python -I`, minimal environment, strict wall-clock timeout, and 4,000-char stdout/stderr truncation caps. Blocked automatically if `CRITICAL` static findings exist.
5. **Strict Severity Gate:** Both `CRITICAL` (`-35`) and `HIGH` (`-32`) findings automatically mark `passed = false` (enforcing zero mutable-default or raw-pointer leaks).
