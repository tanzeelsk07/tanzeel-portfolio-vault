"""Token definitions for the fault-tolerant LLM JSON lexer."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class TokenKind(StrEnum):
    LBRACE = "LBRACE"
    RBRACE = "RBRACE"
    LBRACKET = "LBRACKET"
    RBRACKET = "RBRACKET"
    COLON = "COLON"
    COMMA = "COMMA"
    STRING = "STRING"
    NUMBER = "NUMBER"
    BOOL = "BOOL"
    NULL = "NULL"
    IDENT = "IDENT"
    EOF = "EOF"


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    value: Any
    raw: str
    line: int
    column: int
