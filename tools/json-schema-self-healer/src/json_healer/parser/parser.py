"""Error-recovering recursive-descent JSON parser over the fault-tolerant token stream."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..exceptions import NestingDepthExceededError
from ..lexer.scanner import LexResult, tokenize
from ..lexer.tokens import Token, TokenKind
from ..schemas import RepairStepSchema, UnrecoverableDiagnosticSchema


@dataclass
class ParseOutcome:
    ok: bool
    value: Any
    steps: list[RepairStepSchema] = field(default_factory=list)
    diagnostics: list[UnrecoverableDiagnosticSchema] = field(default_factory=list)
    duplicate_keys: list[str] = field(default_factory=list)
    error_message: str | None = None
    unrecoverable: bool = False


class RecursiveDescentParser:
    """Consumes tokens with deterministic recovery for LLM truncation and punctuation errors."""

    def __init__(self, lex_result: LexResult, *, max_depth: int = 64) -> None:
        self.tokens = lex_result.tokens
        self.pos = 0
        self.max_depth = max_depth
        self.steps: list[RepairStepSchema] = list(lex_result.steps)
        self.diagnostics: list[UnrecoverableDiagnosticSchema] = list(lex_result.diagnostics)
        self.duplicate_keys: list[str] = []
        self._seen_kinds: set[str] = {s.kind for s in self.steps}

    def _peek(self) -> Token:
        return self.tokens[min(self.pos, len(self.tokens) - 1)]

    def _next(self) -> Token:
        tok = self._peek()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def _note(self, kind: str, message: str, *, path: str = "$", confidence: float = 0.9) -> None:
        if kind not in self._seen_kinds:
            self._seen_kinds.add(kind)
            self.steps.append(
                RepairStepSchema(step=0, stage="parser", kind=kind, path=path, message=message, confidence=confidence)
            )

    def parse(self) -> ParseOutcome:
        if self._peek().kind == TokenKind.EOF:
            diag = UnrecoverableDiagnosticSchema(
                code="EMPTY_INPUT",
                severity="ERROR",
                line=1,
                column=1,
                message="Input contains no JSON tokens.",
                recoverable=False,
            )
            self.diagnostics.append(diag)
            return ParseOutcome(False, None, self.steps, self.diagnostics, error_message=diag.message, unrecoverable=True)

        # Reject plain prose with no structural JSON markers and only bare identifiers
        tok0 = self._peek()
        if (
            tok0.kind == TokenKind.IDENT
            and tok0.value not in {"true", "false", "null"}
            and not any(t.kind in {TokenKind.LBRACE, TokenKind.LBRACKET, TokenKind.COLON} for t in self.tokens)
        ):
            diag = UnrecoverableDiagnosticSchema(
                code="PROSE_NO_JSON",
                severity="ERROR",
                line=tok0.line,
                column=tok0.column,
                message="Input appears to be unstructured prose with no JSON payload.",
                recoverable=False,
            )
            self.diagnostics.append(diag)
            return ParseOutcome(False, None, self.steps, self.diagnostics, error_message=diag.message, unrecoverable=True)

        try:
            value = self._parse_value("$", depth=0)
        except NestingDepthExceededError as exc:
            diag = UnrecoverableDiagnosticSchema(
                code=exc.error_code,
                severity="ERROR",
                line=self._peek().line,
                column=self._peek().column,
                message=exc.message,
                recoverable=False,
            )
            self.diagnostics.append(diag)
            return ParseOutcome(False, None, self.steps, self.diagnostics, error_message=exc.message, unrecoverable=True)
        except ValueError as exc:
            diag = UnrecoverableDiagnosticSchema(
                code="UNRECOVERABLE_SYNTAX",
                severity="ERROR",
                line=self._peek().line,
                column=self._peek().column,
                message=str(exc),
                recoverable=False,
            )
            self.diagnostics.append(diag)
            return ParseOutcome(False, None, self.steps, self.diagnostics, error_message=str(exc), unrecoverable=True)

        # Flag severe unexpected errors (e.g., dangling lone key with no value in object)
        severe = any(d.code in {"DANGLING_KEY", "UNEXPECTED_CHARACTER"} for d in self.diagnostics if not d.recoverable)
        if severe:
            err = next(d.message for d in self.diagnostics if not d.recoverable)
            return ParseOutcome(False, value, self.steps, self.diagnostics, self.duplicate_keys, error_message=err, unrecoverable=True)

        # Trailing garbage check
        if self._peek().kind != TokenKind.EOF:
            extra = self._peek()
            if extra.kind in {TokenKind.COMMA, TokenKind.RBRACE, TokenKind.RBRACKET}:
                self._note("trim_trailing_tokens", f"Ignored trailing token {extra.raw!r}", confidence=0.85)
            else:
                self.diagnostics.append(
                    UnrecoverableDiagnosticSchema(
                        code="TRAILING_GARBAGE",
                        severity="WARN",
                        line=extra.line,
                        column=extra.column,
                        message=f"Trailing token {extra.raw!r} ignored after root value.",
                        recoverable=True,
                    )
                )

        return ParseOutcome(True, value, self.steps, self.diagnostics, self.duplicate_keys)

    def _parse_value(self, path: str, *, depth: int) -> Any:
        if depth > self.max_depth:
            raise NestingDepthExceededError(f"Nesting depth exceeded limit of {self.max_depth}.")
        tok = self._peek()
        if tok.kind == TokenKind.LBRACE:
            return self._parse_object(path, depth=depth + 1)
        if tok.kind == TokenKind.LBRACKET:
            return self._parse_array(path, depth=depth + 1)
        if tok.kind in {TokenKind.STRING, TokenKind.NUMBER, TokenKind.BOOL, TokenKind.NULL}:
            self._next()
            return tok.value
        if tok.kind == TokenKind.IDENT:
            self._next()
            self._note("quote_bare_value", f"Quoted bare identifier value {tok.raw!r}", path=path, confidence=0.82)
            return str(tok.value)
        raise ValueError(f"Unexpected token {tok.kind} ({tok.raw!r}) at line {tok.line}, col {tok.column}")

    def _parse_object(self, path: str, *, depth: int) -> dict[str, Any]:
        self._next()  # consume '{'
        obj: dict[str, Any] = {}
        while True:
            tok = self._peek()
            if tok.kind == TokenKind.EOF:
                self._note("close_missing_brace", "Closed missing '}' brace at EOF", path=path, confidence=0.72)
                break
            if tok.kind == TokenKind.RBRACE:
                self._next()
                break
            if tok.kind == TokenKind.COMMA:
                self._note("remove_trailing_comma", "Removed extra/trailing comma in object", path=path, confidence=0.98)
                self._next()
                continue

            if tok.kind == TokenKind.STRING:
                key = str(self._next().value)
            elif tok.kind in {TokenKind.IDENT, TokenKind.NUMBER, TokenKind.BOOL}:
                raw_k = self._next()
                key = str(raw_k.raw)
                self._note("quote_bare_key", "Quoted unquoted object key", path=path, confidence=0.96)
            else:
                raise ValueError(f"Expected object key, got {tok.kind} ({tok.raw!r}) at line {tok.line}, col {tok.column}")

            sep = self._peek()
            if sep.kind == TokenKind.COLON:
                self._next()
            elif sep.kind == TokenKind.EOF:
                self.diagnostics.append(
                    UnrecoverableDiagnosticSchema(
                        code="DANGLING_KEY",
                        severity="ERROR",
                        line=sep.line,
                        column=sep.column,
                        message=f"Object key {key!r} truncated before ':' and value.",
                        recoverable=False,
                    )
                )
                break
            elif sep.kind in {TokenKind.LBRACE, TokenKind.LBRACKET, TokenKind.STRING, TokenKind.NUMBER, TokenKind.BOOL, TokenKind.NULL}:
                self._note("insert_missing_colon", f"Inserted missing ':' after key {key!r}", path=f"{path}.{key}", confidence=0.75)
            else:
                raise ValueError(f"Expected ':' after key {key!r}, got {sep.kind}")

            if self._peek().kind in {TokenKind.EOF, TokenKind.RBRACE, TokenKind.COMMA}:
                self._note("truncated_null_value", f"Filled truncated value for key {key!r} with null", path=f"{path}.{key}", confidence=0.55)
                val: Any = None
            else:
                val = self._parse_value(f"{path}.{key}", depth=depth)

            if key in obj:
                self.duplicate_keys.append(f"{path}.{key}")
                self._note("resolve_duplicate_key", f"Duplicate key {key!r}; kept latest value", path=f"{path}.{key}", confidence=0.78)
            obj[key] = val

            after = self._peek()
            if after.kind == TokenKind.COMMA:
                self._next()
                if self._peek().kind in {TokenKind.RBRACE, TokenKind.EOF}:
                    self._note("remove_trailing_comma", "Removed trailing comma in object", path=path, confidence=0.98)
            elif after.kind == TokenKind.RBRACE or after.kind == TokenKind.EOF:
                continue
            elif after.kind in {TokenKind.STRING, TokenKind.IDENT}:
                self._note("insert_missing_comma", "Inserted missing ',' between object properties", path=path, confidence=0.86)
            else:
                raise ValueError(f"Expected ',' or '}}' in object at line {after.line}, col {after.column}")
        return obj

    def _parse_array(self, path: str, *, depth: int) -> list[Any]:
        self._next()  # consume '['
        arr: list[Any] = []
        idx = 0
        while True:
            tok = self._peek()
            if tok.kind == TokenKind.EOF:
                self._note("close_missing_bracket", "Closed missing ']' bracket at EOF", path=path, confidence=0.72)
                break
            if tok.kind == TokenKind.RBRACKET:
                self._next()
                break
            if tok.kind == TokenKind.COMMA:
                self._note("remove_trailing_comma", "Removed extra/trailing comma in array", path=path, confidence=0.98)
                self._next()
                continue

            arr.append(self._parse_value(f"{path}[{idx}]", depth=depth))
            idx += 1

            after = self._peek()
            if after.kind == TokenKind.COMMA:
                self._next()
                if self._peek().kind in {TokenKind.RBRACKET, TokenKind.EOF}:
                    self._note("remove_trailing_comma", "Removed trailing comma in array", path=path, confidence=0.98)
            elif after.kind == TokenKind.RBRACKET or after.kind == TokenKind.EOF:
                continue
            else:
                self._note("insert_missing_comma", "Inserted missing ',' between array items", path=path, confidence=0.84)
        return arr


def parse_tolerant(raw: str, *, max_depth: int = 64) -> ParseOutcome:
    lex_res = tokenize(raw)
    return RecursiveDescentParser(lex_res, max_depth=max_depth).parse()
