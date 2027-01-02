"""Comment-aware static rubric grader for UE5 C++ and UEFN Verse code."""

from __future__ import annotations

import re

from ue5_qa.exceptions import RubricInputError
from ue5_qa.rubric_grader.rules import RULE_MAP
from ue5_qa.schemas import RubricFinding, RubricGradeReport, RubricLanguage, RubricVerdict

_RAW_PTR_MEMBER_RE = re.compile(
    r"^\s*(?:const\s+)?(?:class\s+)?(U[A-Z]\w*|A[A-Z]\w*)\s*\*\s*(\w+)\s*(?:=[^;]*)?;"
)
_SAFE_PTR_WRAPPER_RE = re.compile(r"\b(?:TObjectPtr|TWeakObjectPtr|TSoftObjectPtr|TSubclassOf|TSharedPtr)\s*<")
_UNSAFE_ANIM_CALL_RE = re.compile(
    r"\b(?:TryGetPawnOwner|GetOwningActor|GetWorld|FindComponentByClass)\s*\(|\bCast\s*<|->\s*GetVelocity\s*\("
)
_SERVER_UFUNC_RE = re.compile(r"UFUNCTION\s*\(([^)]*\bServer\b[^)]*)\)", re.MULTILINE | re.DOTALL)
_SERVER_RPC_DECL_RE = re.compile(r"\bvoid\s+(Server_\w+|\w*Server\w*)\s*\(")
_SYNC_LOAD_RE = re.compile(r"\b(?:LoadSynchronous|StaticLoadObject)\s*\(")
_FALLIBLE_ASSIGN_RE = re.compile(r"^\s*\w+\s*:=\s*(?:\w+\s*\[[^\]]+\]|\w+\s*\?)")
_MAP_SET_RE = re.compile(r"^\s*set\s+\w+\s*\[[^\]]+\]\s*=")
_CURRENCY_MUTATE_RE = re.compile(r"\b(?:set\s+)?(?:Gold|Coins|Currency|Balance|Credits)\s*-=|\bDeduct(?:Gold|Currency)\s*\(")
_CURRENCY_GUARD_RE = re.compile(
    r"\b(?:Gold|Coins|Currency|Balance|Credits)\s*(?:>=|<|>)\s*(?:Cost|Price|Amount)|\bInFlight\s*\?|\bBagCount\s*<"
)


def strip_cpp_comments(code: str) -> str:
    """Replace C++ comments and string literals with spaces while preserving newlines."""
    out: list[str] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            out.append("  ")
            i += 2
            while i < n and code[i] != "\n":
                out.append(" ")
                i += 1
        elif ch == "/" and nxt == "*":
            out.append("  ")
            i += 2
            while i < n and not (code[i] == "*" and i + 1 < n and code[i + 1] == "/"):
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
            if i + 1 < n:
                out.append("  ")
                i += 2
        elif ch == '"':
            out.append(" ")
            i += 1
            while i < n and code[i] != '"':
                if code[i] == "\\" and i + 1 < n:
                    out.append("  ")
                    i += 2
                    continue
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
            if i < n:
                out.append(" ")
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def strip_verse_comments(code: str) -> str:
    """Replace Verse `#` line comments, `<# #>` block comments, and strings while keeping newlines."""
    out: list[str] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""
        if ch == "<" and nxt == "#":
            depth = 1
            out.append("  ")
            i += 2
            while i < n and depth > 0:
                if code[i] == "<" and i + 1 < n and code[i + 1] == "#":
                    depth += 1
                    out.append("  ")
                    i += 2
                elif code[i] == "#" and i + 1 < n and code[i + 1] == ">":
                    depth -= 1
                    out.append("  ")
                    i += 2
                else:
                    out.append("\n" if code[i] == "\n" else " ")
                    i += 1
        elif ch == "#":
            while i < n and code[i] != "\n":
                out.append(" ")
                i += 1
        elif ch == '"':
            out.append(" ")
            i += 1
            while i < n and code[i] != '"':
                if code[i] == "\\" and i + 1 < n:
                    out.append("  ")
                    i += 2
                    continue
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
            if i < n:
                out.append(" ")
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _add_finding(
    findings: list[RubricFinding],
    rule_id: str,
    line_num: int,
    raw_lines: list[str],
) -> None:
    rule = RULE_MAP[rule_id]
    excerpt = raw_lines[line_num - 1].strip()[:140] if 1 <= line_num <= len(raw_lines) else ""
    findings.append(
        RubricFinding(
            rule_id=rule.rule_id,
            severity=rule.severity,
            line=line_num,
            title=rule.title,
            excerpt=excerpt,
            remediation=rule.remediation,
        )
    )


def _extract_brace_blocks(text: str, signature_pattern: re.Pattern[str]) -> list[tuple[int, str]]:
    """Return (start_line, body_text) tuples for brace-delimited function bodies matching pattern."""
    results: list[tuple[int, str]] = []
    for match in signature_pattern.finditer(text):
        brace_idx = text.find("{", match.end())
        if brace_idx == -1:
            continue
        depth = 0
        end_idx = brace_idx
        while end_idx < len(text):
            if text[end_idx] == "{":
                depth += 1
            elif text[end_idx] == "}":
                depth -= 1
                if depth == 0:
                    start_line = text.count("\n", 0, brace_idx) + 1
                    results.append((start_line, text[brace_idx : end_idx + 1]))
                    break
            end_idx += 1
    return results


def _grade_cpp(code: str) -> list[RubricFinding]:
    raw_lines = code.splitlines()
    clean = strip_cpp_comments(code)
    clean_lines = clean.splitlines()
    findings: list[RubricFinding] = []

    in_class = False
    class_depth = 0
    brace_depth = 0
    in_editor_guard = False

    for idx, line in enumerate(clean_lines, start=1):
        stripped = line.strip()
        if "#if" in stripped and "WITH_EDITOR" in stripped:
            in_editor_guard = True
        elif "#endif" in stripped and in_editor_guard:
            in_editor_guard = False

        if re.match(r"^\s*class\b", line) and not stripped.endswith(";"):
            in_class = True
            class_depth = brace_depth + (1 if "{" in line else 0)

        prev_window = "\n".join(clean_lines[max(0, idx - 4) : idx - 1])
        is_member_depth = in_class and brace_depth == class_depth and class_depth >= 1

        # 1. Raw UObject/AActor member pointer check.
        if is_member_depth and not _SAFE_PTR_WRAPPER_RE.search(line):
            ptr_match = _RAW_PTR_MEMBER_RE.match(line)
            if ptr_match and "UPROPERTY" not in prev_window and "UPROPERTY" not in line and not stripped.startswith("return "):
                _add_finding(findings, "UE_GC_RAW_PTR", idx, raw_lines)

        # 2. Synchronous asset loading outside WITH_EDITOR.
        if not in_editor_guard and _SYNC_LOAD_RE.search(line):
            _add_finding(findings, "UE_SYNC_LOAD_STALL", idx, raw_lines)

        # 3. Unthrottled tick check.
        if re.search(r"bCanEverTick\s*=\s*true\s*;", line):
            nearby = "\n".join(clean_lines[max(0, idx - 1) : min(len(clean_lines), idx + 8)])
            has_interval = bool(
                re.search(r"TickInterval\s*=\s*(?!0(?:\.0+)?f?\s*;)\d*\.?\d+f?\s*;", nearby)
                or re.search(r"Set(?:Component|Actor)TickInterval\s*\(\s*(?!0(?:\.0+)?f?\s*\))\d*\.?\d+", clean)
            )
            if not has_interval:
                _add_finding(findings, "UE_TICK_UNTHROTTLED", idx, raw_lines)

        brace_depth += line.count("{") - line.count("}")
        if in_class and "{" in line and class_depth == 0:
            class_depth = brace_depth
        if in_class and brace_depth < class_depth:
            in_class = False
            class_depth = 0

    # 4. Thread-unsafe animation update body check.
    anim_sig = re.compile(r"\bNativeThreadSafeUpdateAnimation\s*\([^)]*\)")
    for body_start_line, body in _extract_brace_blocks(clean, anim_sig):
        for offset, bline in enumerate(body.splitlines()):
            if _UNSAFE_ANIM_CALL_RE.search(bline):
                _add_finding(findings, "UE_ANIM_THREAD_UNSAFE", body_start_line + offset, raw_lines)
                break

    # 5. Server RPC validation & authority check.
    for match in _SERVER_UFUNC_RE.finditer(clean):
        spec = match.group(1)
        line_num = clean.count("\n", 0, match.start()) + 1
        after = clean[match.end() : match.end() + 200]
        rpc_match = _SERVER_RPC_DECL_RE.search(after)
        if "WithValidation" not in spec:
            _add_finding(findings, "UE_SERVER_RPC_UNVALIDATED", line_num, raw_lines)
            continue
        if rpc_match:
            rpc_name = rpc_match.group(1)
            impl_pat = re.compile(rf"\b{re.escape(rpc_name)}_Implementation\s*\([^)]*\)")
            impl_blocks = _extract_brace_blocks(clean, impl_pat)
            val_present = f"{rpc_name}_Validate" in clean
            if impl_blocks and (not val_present or not any("HasAuthority" in blk for _, blk in impl_blocks)):
                _add_finding(findings, "UE_SERVER_RPC_UNVALIDATED", line_num, raw_lines)

    return findings


def _grade_verse(code: str) -> list[RubricFinding]:
    raw_lines = code.splitlines()
    clean = strip_verse_comments(code)
    clean_lines = clean.splitlines()
    findings: list[RubricFinding] = []

    n = len(clean_lines)
    for idx, line in enumerate(clean_lines):
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip(" "))

        # 1. Unbounded loop: check.
        if stripped == "loop:" or stripped.startswith("loop:"):
            block_lines: list[str] = []
            for j in range(idx + 1, n):
                next_line = clean_lines[j]
                if not next_line.strip():
                    continue
                next_indent = len(next_line) - len(next_line.lstrip(" "))
                if next_indent <= indent:
                    break
                block_lines.append(next_line)
            block_text = "\n".join(block_lines)
            if not re.search(r"\b(?:Sleep|break|return|race)\b", block_text):
                _add_finding(findings, "VERSE_UNBOUNDED_LOOP", idx + 1, raw_lines)

        # 2. Fallible option/map access outside failure context.
        if (_FALLIBLE_ASSIGN_RE.match(line) or _MAP_SET_RE.match(line)) and not re.search(
            r"\b(?:if|for|else\s+if)\s*\(", stripped
        ):
            # Look back at enclosing line header for <decides> or <transacts> or `if (` multi-line header.
            prev_ctx = "\n".join(clean_lines[max(0, idx - 3) : idx])
            if not re.search(r"<decides>|<transacts>|\bif\s*\([^)]*$", prev_ctx):
                _add_finding(findings, "VERSE_OPTION_UNSAFE_UNWRAP", idx + 1, raw_lines)

        # 3. Non-atomic currency mutation before validation check.
        if _CURRENCY_MUTATE_RE.search(line):
            prior_block: list[str] = []
            for j in range(idx - 1, -1, -1):
                pline = clean_lines[j]
                if not pline.strip():
                    continue
                pindent = len(pline) - len(pline.lstrip(" "))
                if pindent < indent and re.search(r":=\s*|\)\s*:", pline):
                    prior_block.append(pline)
                    break
                prior_block.append(pline)
                if len(prior_block) >= 14:
                    break
            prior_text = "\n".join(prior_block)
            if not _CURRENCY_GUARD_RE.search(prior_text):
                _add_finding(findings, "VERSE_SHOP_NONATOMIC", idx + 1, raw_lines)

    return findings


def grade_submission(code: str, language: RubricLanguage, filename: str = "snippet") -> RubricGradeReport:
    """Grade UE5 C++ or UEFN Verse code and return a structured rubric report."""
    if language not in {"cpp", "verse"}:
        raise RubricInputError(f"Unsupported language '{language}'. Expected 'cpp' or 'verse'.")

    findings = _grade_cpp(code) if language == "cpp" else _grade_verse(code)
    findings.sort(key=lambda f: (f.line, f.rule_id))

    penalty = sum(RULE_MAP[f.rule_id].penalty for f in findings)
    score = round(max(0.0, 100.0 - penalty), 2)
    blocking = sum(1 for f in findings if f.severity in {"CRITICAL", "HIGH"})

    if blocking > 0 or score < 70.0:
        verdict: RubricVerdict = "REJECT"
    elif findings:
        verdict = "NEEDS_REVISION"
    else:
        verdict = "PASS"

    return RubricGradeReport(
        filename=filename,
        language=language,
        score=score,
        verdict=verdict,
        findings=findings,
        lines_scanned=len(code.splitlines()),
        blocking_count=blocking,
    )
