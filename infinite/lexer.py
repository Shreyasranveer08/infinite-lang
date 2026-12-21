"""Unicode-aware, indentation-based Lexer for Infinite Language."""

import unicodedata
from typing import Dict, List

from .errors import LexerError
from .tokens import Token, TokenType


def _is_ident_start(ch: str) -> bool:
    if ch == "_":
        return True
    cat = unicodedata.category(ch)
    return cat.startswith("L")


def _is_ident_cont(ch: str) -> bool:
    if ch == "_":
        return True
    cat = unicodedata.category(ch)
    # Include L* (letters), M* (combining marks / matras for Indic/Arabic scripts!), and Nd/Nl (digits)
    return cat.startswith("L") or cat.startswith("M") or cat in ("Nd", "Nl")


TWO_CHAR_OPS = {
    "==": TokenType.EQ,
    "!=": TokenType.NEQ,
    "<=": TokenType.LTE,
    ">=": TokenType.GTE,
    "//": TokenType.DOUBLE_SLASH,
    "**": TokenType.DOUBLE_STAR,
    "+=": TokenType.PLUS_EQ,
    "-=": TokenType.MINUS_EQ,
    "*=": TokenType.STAR_EQ,
    "/=": TokenType.SLASH_EQ,
    "%=": TokenType.PERCENT_EQ,
}

SINGLE_CHAR_TOKENS = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.PERCENT,
    "=": TokenType.ASSIGN,
    "<": TokenType.LT,
    ">": TokenType.GT,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    ":": TokenType.COLON,
    ",": TokenType.COMMA,
    ".": TokenType.DOT,
}

ESCAPE_MAP = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    "\\": "\\",
    '"': '"',
    "'": "'",
    "0": "\0",
}


class Lexer:
    """Converts Infinite source code (in any human language) into tokens."""

    def __init__(self, source: str, keywords: Dict[str, TokenType]):
        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        self.keywords = keywords
        self.length = len(self.source)
        self.pos = 0
        self.line = 1
        self.col = 1
        self.indent_stack: List[int] = [0]
        self.bracket_depth = 0

    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        if idx >= self.length:
            return ""
        return self.source[idx]

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        at_line_start = True

        while self.pos < self.length:
            if at_line_start and self.bracket_depth == 0:
                indent = 0
                start_col = self.col
                while self.pos < self.length:
                    ch = self._peek()
                    if ch == " ":
                        indent += 1
                        self._advance()
                    elif ch == "\t":
                        indent += 4 - (indent % 4)
                        self._advance()
                    else:
                        break

                ch = self._peek()
                if ch == "\n":
                    self._advance()
                    continue
                if ch == "#":
                    self._skip_comment()
                    continue
                if ch == "":
                    break

                current_indent = self.indent_stack[-1]
                if indent > current_indent:
                    self.indent_stack.append(indent)
                    tokens.append(Token(TokenType.INDENT, indent, self.line, start_col))
                elif indent < current_indent:
                    while indent < self.indent_stack[-1]:
                        self.indent_stack.pop()
                        tokens.append(Token(TokenType.DEDENT, indent, self.line, start_col))
                    if indent != self.indent_stack[-1]:
                        raise LexerError(
                            "Inconsistent indentation level",
                            self.line,
                            start_col,
                            self.source,
                        )
                at_line_start = False

            ch = self._peek()
            if not ch:
                break

            if ch in (" ", "\t"):
                self._advance()
                continue

            if ch == "#":
                self._skip_comment()
                continue

            if ch == "\n":
                nl_line, nl_col = self.line, self.col
                self._advance()
                if self.bracket_depth == 0:
                    if tokens and tokens[-1].type not in (TokenType.NEWLINE, TokenType.INDENT, TokenType.DEDENT):
                        tokens.append(Token(TokenType.NEWLINE, "\\n", nl_line, nl_col))
                    at_line_start = True
                continue

            # String literal (regular or triple-quoted, plus f-string prefix)
            if ch in ('"', "'"):
                tokens.append(self._read_string())
                continue
            if ch in ("f", "F") and self._peek(1) in ('"', "'"):
                tokens.append(self._read_string(is_fstring=True))
                continue

            # Number literal
            if ch.isascii() and ch.isdigit():
                tokens.append(self._read_number())
                continue

            # Unicode identifier or keyword
            if _is_ident_start(ch):
                tokens.append(self._read_ident_or_keyword())
                continue

            # Two-char operators
            two = ch + self._peek(1)
            if two in TWO_CHAR_OPS:
                line, col = self.line, self.col
                self._advance()
                self._advance()
                tokens.append(Token(TWO_CHAR_OPS[two], two, line, col))
                continue

            # Single-char operators and delimiters
            if ch in SINGLE_CHAR_TOKENS:
                line, col = self.line, self.col
                tok_type = SINGLE_CHAR_TOKENS[ch]
                if tok_type in (TokenType.LPAREN, TokenType.LBRACKET, TokenType.LBRACE):
                    self.bracket_depth += 1
                elif tok_type in (TokenType.RPAREN, TokenType.RBRACKET, TokenType.RBRACE):
                    self.bracket_depth = max(0, self.bracket_depth - 1)
                self._advance()
                tokens.append(Token(tok_type, ch, line, col))
                continue

            raise LexerError(
                f"Unexpected character {ch!r}",
                self.line,
                self.col,
                self.source,
            )

        if tokens and tokens[-1].type not in (TokenType.NEWLINE, TokenType.DEDENT, TokenType.INDENT):
            tokens.append(Token(TokenType.NEWLINE, "\\n", self.line, self.col))

        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            tokens.append(Token(TokenType.DEDENT, 0, self.line, self.col))

        tokens.append(Token(TokenType.EOF, None, self.line, self.col))
        return tokens

    def _skip_comment(self) -> None:
        while self.pos < self.length and self._peek() != "\n":
            self._advance()

    def _read_number(self) -> Token:
        line, col = self.line, self.col
        chars: List[str] = []
        is_float = False
        while self.pos < self.length:
            ch = self._peek()
            if ch.isascii() and ch.isdigit():
                chars.append(self._advance())
            elif ch == "_" and self._peek(1).isascii() and self._peek(1).isdigit():
                self._advance()
            elif ch == "." and not is_float and self._peek(1).isascii() and self._peek(1).isdigit():
                is_float = True
                chars.append(self._advance())
            else:
                break
        raw = "".join(chars)
        val = float(raw) if is_float else int(raw)
        return Token(TokenType.NUMBER, val, line, col, raw=raw)

    def _read_string(self, is_fstring: bool = False) -> Token:
        line, col = self.line, self.col
        if is_fstring:
            self._advance()  # consume 'f'
        quote = self._advance()
        triple = False
        if self._peek() == quote and self._peek(1) == quote:
            triple = True
            self._advance()
            self._advance()

        chars: List[str] = []
        while self.pos < self.length:
            ch = self._peek()
            if triple:
                if ch == quote and self._peek(1) == quote and self._peek(2) == quote:
                    self._advance()
                    self._advance()
                    self._advance()
                    val = "".join(chars)
                    return Token(
                        TokenType.STRING,
                        val,
                        line,
                        col,
                        raw=("f" if is_fstring else "") + quote * 3 + val + quote * 3,
                    )
            else:
                if ch == quote:
                    self._advance()
                    val = "".join(chars)
                    return Token(
                        TokenType.STRING,
                        val,
                        line,
                        col,
                        raw=("f" if is_fstring else "") + quote + val + quote,
                    )
                if ch == "\n":
                    raise LexerError("Unterminated string literal", line, col, self.source)

            if ch == "\\":
                self._advance()
                esc = self._peek()
                if not esc:
                    raise LexerError("Unterminated escape sequence", self.line, self.col, self.source)
                self._advance()
                chars.append(ESCAPE_MAP.get(esc, "\\" + esc))
            else:
                chars.append(self._advance())

        raise LexerError("Unterminated string literal", line, col, self.source)

    def _read_ident_or_keyword(self) -> Token:
        line, col = self.line, self.col
        chars: List[str] = []
        while self.pos < self.length and _is_ident_cont(self._peek()):
            chars.append(self._advance())
        raw = "".join(chars)

        tok_type = self.keywords.get(raw)
        if tok_type is not None:
            if tok_type == TokenType.TRUE:
                return Token(tok_type, True, line, col, raw=raw)
            if tok_type == TokenType.FALSE:
                return Token(tok_type, False, line, col, raw=raw)
            if tok_type == TokenType.NONE:
                return Token(tok_type, None, line, col, raw=raw)
            return Token(tok_type, tok_type.name, line, col, raw=raw)

        return Token(TokenType.IDENT, raw, line, col, raw=raw)
