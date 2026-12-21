"""Canonical token types and Token representation for Infinite Language."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Any


class TokenType(Enum):
    # Literals & identifiers
    NUMBER = auto()
    STRING = auto()
    IDENT = auto()

    # Structure
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()

    # Keywords (canonical internal tokens — any human language maps to these!)
    IF = auto()
    ELIF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    REPEAT = auto()
    IN = auto()
    DEF = auto()
    CLASS = auto()
    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()
    PASS = auto()
    TRUE = auto()
    FALSE = auto()
    NONE = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    TRY = auto()
    EXCEPT = auto()
    IMPORT = auto()

    # Operators
    PLUS = auto()          # +
    MINUS = auto()         # -
    STAR = auto()          # *
    SLASH = auto()         # /
    DOUBLE_SLASH = auto()  # //
    PERCENT = auto()       # %
    DOUBLE_STAR = auto()   # **

    ASSIGN = auto()        # =
    PLUS_EQ = auto()       # +=
    MINUS_EQ = auto()      # -=
    STAR_EQ = auto()       # *=
    SLASH_EQ = auto()      # /=
    PERCENT_EQ = auto()    # %=

    EQ = auto()            # ==
    NEQ = auto()           # !=
    LT = auto()            # <
    GT = auto()            # >
    LTE = auto()           # <=
    GTE = auto()           # >=

    # Delimiters
    LPAREN = auto()        # (
    RPAREN = auto()        # )
    LBRACKET = auto()      # [
    RBRACKET = auto()      # ]
    LBRACE = auto()        # {
    RBRACE = auto()        # }
    COLON = auto()         # :
    COMMA = auto()         # ,
    DOT = auto()           # .


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: Any
    line: int
    column: int
    raw: str = ""

    def __repr__(self) -> str:
        if self.raw and self.raw != str(self.value):
            return f"Token({self.type.name}, {self.raw!r}->{self.value!r}, {self.line}:{self.column})"
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.column})"
