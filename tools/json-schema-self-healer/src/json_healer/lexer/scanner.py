"""Fault-tolerant lexer handling LLM markdown fences, prose, comments, smart/single/inner quotes, and Python/JS literals."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from ..schemas import RepairStepSchema, UnrecoverableDiagnosticSchema
from .tokens import Token, TokenKind

_CLOSED_FENCE_RE = re.compile(r"```(?:json|jsonc|json5|javascript|js|python|py)?\s*([\s\S]*?)```", re.IGNORECASE)
_OPEN_FENCE_RE = re.compile(r"^\s*```(?:json|jsonc|json5|javascript|js|python|py)?\s*", re.IGNORECASE)
_HEX_RE = re.compile(r"^-?0[xX][0-9a-fA-F_]+")
_BIN_RE = re.compile(r"^-?0[bB][01_]+")
_OCT_RE = re.compile(r"^-?0[oO][0-7_]+")
_NUM_RE = re.compile(r"^[+-]?(?:\d[\d_]*(?:\.\d[\d_]*)?|\.\d[\d_]*)(?:[eE][+-]?\d+)?\.?")
_IDENT_RE = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$\-]*")

_SMART_TRANS = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "\u00a0": " "})

_ESCAPES: dict[str, str] = {
    '"': '"',
    "'": "'",
    "\\": "\\",
    "/": "/",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
}


@dataclass
class LexResult:
    source: str
    tokens: list[Token]
    steps: list[RepairStepSchema] = field(default_factory=list)
    diagnostics: list[UnrecoverableDiagnosticSchema] = field(default_factory=list)
    had_fence: bool = False
    had_prose_wrapper: bool = False
    unterminated_string: bool = False


def extract_json_envelope(raw: str) -> tuple[str, list[RepairStepSchema], bool, bool]:
    """Strip markdown code fences, smart quotes, and surrounding prose wrappers."""
    steps: list[RepairStepSchema] = []
    s = raw.lstrip("\ufeff").strip()
    had_fence = False
    had_prose = False

    closed = _CLOSED_FENCE_RE.search(s)
    if closed:
        s = closed.group(1).strip()
        had_fence = True
        steps.append(RepairStepSchema(step=0, stage="lexer", kind="strip_fence", message="Stripped markdown code fence", confidence=0.99))
    elif _OPEN_FENCE_RE.match(s):
        s = _OPEN_FENCE_RE.sub("", s)
        s = re.sub(r"```\s*$", "", s).strip()
        had_fence = True
        steps.append(RepairStepSchema(step=0, stage="lexer", kind="strip_unclosed_fence", message="Stripped unclosed markdown code fence", confidence=0.95))

    translated = s.translate(_SMART_TRANS)
    if translated != s:
        s = translated
        steps.append(RepairStepSchema(step=0, stage="lexer", kind="normalize_smart_quotes", message="Normalized typographic smart quotes", confidence=0.99))

    # Strip prose prefix/suffix around an apparent JSON object/array envelope
    if s and s[0] not in "{[\"'0123456789-+tTfFnN":
        first_obj = s.find("{")
        first_arr = s.find("[")
        candidates = [i for i in (first_obj, first_arr) if i != -1]
        if candidates:
            start = min(candidates)
            # Reject prose mentioning stray braces with no colon/value structure
            s = s[start:].strip()
            had_prose = True
            steps.append(RepairStepSchema(step=0, stage="lexer", kind="strip_prose_prefix", message="Stripped leading prose wrapper", confidence=0.92))

    # Trim trailing prose after the last closing brace/bracket when top-level started with { or [
    if s and s[0] in "{[":
        close_ch = "}" if s[0] == "{" else "]"
        last_close = s.rfind(close_ch)
        if last_close != -1 and last_close < len(s) - 1:
            tail = s[last_close + 1 :].strip()
            # Only strip when tail is prose (not comments or trailing commas)
            if tail and not tail.startswith(("//", "/*", "#", ",")):
                s = s[: last_close + 1].rstrip()
                had_prose = True
                steps.append(RepairStepSchema(step=0, stage="lexer", kind="strip_prose_suffix", message="Stripped trailing prose wrapper", confidence=0.92))

    return s, steps, had_fence, had_prose


def tokenize(raw: str) -> LexResult:
    """Tokenize broken or valid JSON/JSON5/Python-like LLM output into a stream of Tokens."""
    src, steps, had_fence, had_prose = extract_json_envelope(raw)
    tokens: list[Token] = []
    diagnostics: list[UnrecoverableDiagnosticSchema] = []
    unterminated_str = False
    n = len(src)
    i = 0
    line = 1
    col = 1

    seen_repair_kinds: set[str] = {st.kind for st in steps}

    def note(kind: str, message: str, confidence: float = 0.95) -> None:
        if kind not in seen_repair_kinds:
            seen_repair_kinds.add(kind)
            steps.append(RepairStepSchema(step=0, stage="lexer", kind=kind, message=message, confidence=confidence))

    def advance(ch: str) -> None:
        nonlocal i, line, col
        i += 1
        if ch == "\n":
            line += 1
            col = 1
        else:
            col += 1

    while i < n:
        ch = src[i]

        # Whitespace
        if ch in " \t\r\n":
            advance(ch)
            continue

        # Comments: //, /* */, #
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            note("strip_line_comment", "Removed JS/C++ line comment", 0.99)
            while i < n and src[i] != "\n":
                advance(src[i])
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            note("strip_block_comment", "Removed C block comment", 0.99)
            advance(ch)
            advance(src[i])
            while i < n and not (src[i] == "*" and i + 1 < n and src[i + 1] == "/"):
                advance(src[i])
            if i + 1 < n:
                advance(src[i])
                advance(src[i])
            continue
        if ch == "#":
            note("strip_python_comment", "Removed Python # comment", 0.98)
            while i < n and src[i] != "\n":
                advance(src[i])
            continue

        # Single-char structural punctuation
        if ch == "{":
            tokens.append(Token(TokenKind.LBRACE, "{", "{", line, col))
            advance(ch)
            continue
        if ch == "}":
            tokens.append(Token(TokenKind.RBRACE, "}", "}", line, col))
            advance(ch)
            continue
        if ch == "[":
            tokens.append(Token(TokenKind.LBRACKET, "[", "[", line, col))
            advance(ch)
            continue
        if ch == "]":
            tokens.append(Token(TokenKind.RBRACKET, "]", "]", line, col))
            advance(ch)
            continue
        if ch == ":":
            tokens.append(Token(TokenKind.COLON, ":", ":", line, col))
            advance(ch)
            continue
        if ch == ",":
            tokens.append(Token(TokenKind.COMMA, ",", ",", line, col))
            advance(ch)
            continue

        # String literal (double or single quote) with inner-quote lookahead recovery
        if ch in ('"', "'"):
            quote = ch
            if quote == "'":
                note("single_to_double_quote", "Converted single quotes to double quotes", 0.98)
            start_line, start_col = line, col
            start_i = i
            advance(ch)
            chars: list[str] = []
            closed = False
            while i < n:
                cur = src[i]
                if cur == "\\":
                    advance(cur)
                    if i >= n:
                        break
                    esc = src[i]
                    if esc == "u" and i + 4 < n:
                        hex_digits = src[i + 1 : i + 5]
                        try:
                            chars.append(chr(int(hex_digits, 16)))
                            for _ in range(5):
                                advance(src[i])
                            continue
                        except ValueError:
                            chars.append("u")
                            advance(esc)
                            continue
                    chars.append(_ESCAPES.get(esc, esc))
                    advance(esc)
                    continue
                if cur == quote:
                    # Look ahead past horizontal whitespace to distinguish real closing quote from inner unescaped quote
                    j = i + 1
                    while j < n and src[j] in " \t":
                        j += 1
                    if j >= n or src[j] in ":,}]\r\n":
                        advance(cur)
                        closed = True
                        break
                    # Treat as unescaped inner quote inside string content
                    note("escape_inner_quote", "Escaped unescaped inner quote inside string", 0.86)
                    chars.append(cur)
                    advance(cur)
                    continue
                if cur == "\n":
                    note("control_newline_in_string", "Normalized raw newline inside string", 0.88)
                    chars.append("\n")
                    advance(cur)
                    continue
                chars.append(cur)
                advance(cur)
            if not closed:
                unterminated_str = True
                note("close_unterminated_string", "Closed unterminated string literal at EOF", 0.65)
                diagnostics.append(
                    UnrecoverableDiagnosticSchema(
                        code="UNTERMINATED_STRING",
                        severity="WARN",
                        line=start_line,
                        column=start_col,
                        message="String literal reached EOF without closing quote.",
                        recoverable=True,
                    )
                )
            tokens.append(Token(TokenKind.STRING, "".join(chars), src[start_i:i], start_line, start_col))
            continue

        # Numbers (hex, bin, oct, leading +, trailing ., underscores)
        slice_rest = src[i:]
        if ch in "+-." or ch.isdigit():
            parsed_num: Any = None
            raw_num = ""
            for regex, base, kind_note in (
                (_HEX_RE, 16, ("convert_hex_number", "Converted hexadecimal literal to integer")),
                (_BIN_RE, 2, ("convert_bin_number", "Converted binary literal to integer")),
                (_OCT_RE, 8, ("convert_oct_number", "Converted octal literal to integer")),
            ):
                m = regex.match(slice_rest)
                if m:
                    raw_num = m.group(0)
                    parsed_num = int(raw_num.replace("_", ""), base)
                    note(kind_note[0], kind_note[1], 0.94)
                    break
            if parsed_num is None:
                m = _NUM_RE.match(slice_rest)
                if m:
                    raw_num = m.group(0)
                    clean_num = raw_num.replace("_", "")
                    if "_" in raw_num:
                        note("strip_num_underscores", "Removed numeric underscore separators", 0.96)
                    if clean_num.startswith("+"):
                        note("strip_leading_plus", "Removed non-standard leading '+' on number", 0.96)
                        clean_num = clean_num[1:]
                    if clean_num.endswith("."):
                        note("pad_trailing_decimal", "Completed trailing decimal point with '.0'", 0.92)
                        clean_num += "0"
                    if clean_num.startswith("."):
                        note("pad_leading_decimal", "Prefixed leading decimal with '0'", 0.92)
                        clean_num = "0" + clean_num
                    if clean_num.startswith("-."):
                        note("pad_leading_decimal", "Prefixed leading decimal with '0'", 0.92)
                        clean_num = "-0" + clean_num[1:]
                    if any(c in clean_num for c in ".eE"):
                        parsed_num = float(clean_num)
                    else:
                        parsed_num = int(clean_num)
            if parsed_num is not None:
                start_line, start_col = line, col
                for c in raw_num:
                    advance(c)
                tokens.append(Token(TokenKind.NUMBER, parsed_num, raw_num, start_line, start_col))
                continue

        # Identifiers / keywords (true/false/null/True/False/None/NaN/Infinity/undefined/bare keys)
        m_ident = _IDENT_RE.match(slice_rest)
        if m_ident:
            word = m_ident.group(0)
            start_line, start_col = line, col
            for c in word:
                advance(c)
            if word == "true":
                tokens.append(Token(TokenKind.BOOL, True, word, start_line, start_col))
            elif word == "True":
                note("python_true", "Converted Python True -> true", 0.99)
                tokens.append(Token(TokenKind.BOOL, True, word, start_line, start_col))
            elif word == "false":
                tokens.append(Token(TokenKind.BOOL, False, word, start_line, start_col))
            elif word == "False":
                note("python_false", "Converted Python False -> false", 0.99)
                tokens.append(Token(TokenKind.BOOL, False, word, start_line, start_col))
            elif word == "null":
                tokens.append(Token(TokenKind.NULL, None, word, start_line, start_col))
            elif word == "None":
                note("python_none", "Converted Python None -> null", 0.99)
                tokens.append(Token(TokenKind.NULL, None, word, start_line, start_col))
            elif word == "undefined":
                note("js_undefined", "Converted JS undefined -> null", 0.94)
                tokens.append(Token(TokenKind.NULL, None, word, start_line, start_col))
            elif word in {"NaN", "Infinity", "inf"} or word == "-Infinity" or word == "-inf":
                note("nonfinite_to_null", f"Converted non-finite literal {word} -> null", 0.91)
                tokens.append(Token(TokenKind.NULL, None, word, start_line, start_col))
            else:
                tokens.append(Token(TokenKind.IDENT, word, word, start_line, start_col))
            continue

        # Handle -Infinity token when '-' wasn't followed by a digit
        if slice_rest.startswith(("-Infinity", "-inf", "+Infinity")):
            tok_txt = "-Infinity" if slice_rest.startswith("-Infinity") else ("+Infinity" if slice_rest.startswith("+Infinity") else "-inf")
            start_line, start_col = line, col
            for c in tok_txt:
                advance(c)
            note("nonfinite_to_null", f"Converted non-finite literal {tok_txt} -> null", 0.91)
            tokens.append(Token(TokenKind.NULL, None, tok_txt, start_line, start_col))
            continue

        # Unknown character — record diagnostic and skip
        diagnostics.append(
            UnrecoverableDiagnosticSchema(
                code="UNEXPECTED_CHARACTER",
                severity="ERROR",
                line=line,
                column=col,
                message=f"Unexpected character {ch!r}",
                recoverable=False,
            )
        )
        advance(ch)

    tokens.append(Token(TokenKind.EOF, None, "", line, col))
    return LexResult(
        source=src,
        tokens=tokens,
        steps=steps,
        diagnostics=diagnostics,
        had_fence=had_fence,
        had_prose_wrapper=had_prose,
        unterminated_string=unterminated_str,
    )
