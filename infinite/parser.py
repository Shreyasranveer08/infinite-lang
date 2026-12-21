"""Recursive-descent parser for Infinite Language (Python-like syntax)."""

from typing import List, Optional, Tuple

from .ast_nodes import (
    AssignStmt,
    AttrExpr,
    BinaryOp,
    BreakStmt,
    CallExpr,
    ClassDef,
    ContinueStmt,
    DictExpr,
    ExprStmt,
    FStringExpr,
    ForStmt,
    FuncDef,
    Identifier,
    IfStmt,
    ImportStmt,
    IndexAssignStmt,
    IndexExpr,
    ListCompExpr,
    ListExpr,
    Literal,
    Node,
    PassStmt,
    Program,
    RepeatStmt,
    ReturnStmt,
    SliceExpr,
    TryExceptStmt,
    UnaryOp,
    WhileStmt,
)
from .errors import ParserError
from .tokens import Token, TokenType

AUG_ASSIGN_OPS = {
    TokenType.ASSIGN: "=",
    TokenType.PLUS_EQ: "+=",
    TokenType.MINUS_EQ: "-=",
    TokenType.STAR_EQ: "*=",
    TokenType.SLASH_EQ: "/=",
    TokenType.PERCENT_EQ: "%=",
}


class Parser:
    """Parses a stream of Infinite tokens into an AST."""

    def __init__(self, tokens: List[Token], source: str = "", keywords=None, print_names=None):
        self.tokens = tokens
        self.source = source
        self.keywords = keywords or {}
        self.print_names = set(print_names) if print_names else {"print", "say", "show", "dikhao", "छापो"}
        self.pos = 0

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def _match(self, *types: TokenType) -> Optional[Token]:
        if self._current().type in types:
            return self._advance()
        return None

    def _expect(self, tok_type: TokenType, message: str = "") -> Token:
        tok = self._current()
        if tok.type != tok_type:
            msg = message or f"Expected {tok_type.name}, got {tok.type.name} ({tok.raw or tok.value!r})"
            raise ParserError(msg, tok.line, tok.column, self.source)
        return self._advance()

    def _skip_newlines(self) -> None:
        while self._current().type == TokenType.NEWLINE:
            self._advance()

    def parse(self) -> Program:
        stmts: List[Node] = []
        self._skip_newlines()
        while self._current().type != TokenType.EOF:
            stmts.append(self._parse_statement())
            self._skip_newlines()
        return Program(statements=stmts, line=1, column=1)

    def _parse_block(self) -> List[Node]:
        # Infinite Easy Syntax: ':' is OPTIONAL before an indented block!
        has_colon = self._match(TokenType.COLON) is not None
        if self._current().type != TokenType.NEWLINE:
            if not has_colon:
                tok = self._current()
                raise ParserError("Expected ':' or newline before block", tok.line, tok.column, self.source)
            stmt = self._parse_simple_statement()
            if self._current().type == TokenType.NEWLINE:
                self._advance()
            return [stmt]

        self._skip_newlines()
        self._expect(TokenType.INDENT, "Expected indented block")
        stmts: List[Node] = []
        self._skip_newlines()
        while self._current().type not in (TokenType.DEDENT, TokenType.EOF):
            stmts.append(self._parse_statement())
            self._skip_newlines()
        if self._current().type == TokenType.DEDENT:
            self._advance()
        if not stmts:
            tok = self._current()
            raise ParserError("Expected at least one statement in block", tok.line, tok.column, self.source)
        return stmts

    def _parse_statement(self) -> Node:
        tok = self._current()
        if tok.type == TokenType.IF:
            return self._parse_if()
        if tok.type == TokenType.WHILE:
            return self._parse_while()
        if tok.type == TokenType.FOR:
            return self._parse_for()
        if tok.type == TokenType.REPEAT:
            return self._parse_repeat()
        if tok.type == TokenType.DEF:
            return self._parse_funcdef()
        if tok.type == TokenType.CLASS:
            return self._parse_classdef()
        if tok.type == TokenType.TRY:
            return self._parse_try()
        stmt = self._parse_simple_statement()
        if self._current().type == TokenType.NEWLINE:
            self._advance()
        elif self._current().type not in (TokenType.EOF, TokenType.DEDENT):
            cur = self._current()
            raise ParserError(
                f"Expected newline, got {cur.raw or cur.value!r}",
                cur.line,
                cur.column,
                self.source,
            )
        return stmt

    def _parse_simple_statement(self) -> Node:
        tok = self._current()
        if tok.type == TokenType.RETURN:
            self._advance()
            if self._current().type in (TokenType.NEWLINE, TokenType.EOF, TokenType.DEDENT):
                return ReturnStmt(value=None, line=tok.line, column=tok.column)
            return ReturnStmt(value=self._parse_expr(), line=tok.line, column=tok.column)
        if tok.type == TokenType.BREAK:
            self._advance()
            return BreakStmt(line=tok.line, column=tok.column)
        if tok.type == TokenType.CONTINUE:
            self._advance()
            return ContinueStmt(line=tok.line, column=tok.column)
        if tok.type == TokenType.PASS:
            self._advance()
            return PassStmt(line=tok.line, column=tok.column)
        if tok.type == TokenType.IMPORT:
            self._advance()
            name_tok = self._expect(TokenType.IDENT, "Expected module name after import")
            return ImportStmt(module_name=name_tok.value, line=tok.line, column=tok.column)

        # Infinite Easy Syntax: allow paren-free print statements like `say "Hello", name`
        if tok.type == TokenType.IDENT and tok.value in self.print_names:
            nxt = self._peek()
            if nxt.type not in (
                TokenType.LPAREN,
                TokenType.ASSIGN,
                TokenType.PLUS_EQ,
                TokenType.MINUS_EQ,
                TokenType.STAR_EQ,
                TokenType.SLASH_EQ,
                TokenType.PERCENT_EQ,
                TokenType.DOT,
                TokenType.LBRACKET,
                TokenType.NEWLINE,
                TokenType.EOF,
                TokenType.DEDENT,
            ):
                fn_tok = self._advance()
                args: List[Node] = [self._parse_expr()]
                while self._match(TokenType.COMMA):
                    args.append(self._parse_expr())
                return ExprStmt(
                    expr=CallExpr(
                        callee=Identifier(name=fn_tok.value, line=fn_tok.line, column=fn_tok.column),
                        args=args,
                        kwargs=[],
                        line=fn_tok.line,
                        column=fn_tok.column,
                    ),
                    line=fn_tok.line,
                    column=fn_tok.column,
                )

        expr = self._parse_expr()
        if self._current().type in AUG_ASSIGN_OPS:
            op_tok = self._advance()
            op = AUG_ASSIGN_OPS[op_tok.type]
            value = self._parse_expr()
            if isinstance(expr, Identifier):
                return AssignStmt(name=expr.name, value=value, op=op, line=expr.line, column=expr.column)
            if isinstance(expr, IndexExpr):
                return IndexAssignStmt(
                    target=expr.target, index=expr.index, value=value, op=op, line=expr.line, column=expr.column
                )
            if isinstance(expr, AttrExpr):
                return IndexAssignStmt(
                    target=expr.target, index=Literal(value=expr.attr, line=expr.line, column=expr.column), value=value, op=op, line=expr.line, column=expr.column
                )
            raise ParserError("Invalid assignment target", op_tok.line, op_tok.column, self.source)

        return ExprStmt(expr=expr, line=expr.line, column=expr.column)

    def _parse_if(self) -> IfStmt:
        tok = self._expect(TokenType.IF)
        cond = self._parse_expr()
        body = self._parse_block()
        branches = [(cond, body)]
        else_body = None

        self._skip_newlines()
        while self._current().type == TokenType.ELIF:
            self._advance()
            elif_cond = self._parse_expr()
            elif_body = self._parse_block()
            branches.append((elif_cond, elif_body))
            self._skip_newlines()

        if self._current().type == TokenType.ELSE:
            self._advance()
            else_body = self._parse_block()

        return IfStmt(branches=branches, else_body=else_body, line=tok.line, column=tok.column)

    def _parse_while(self) -> WhileStmt:
        tok = self._expect(TokenType.WHILE)
        cond = self._parse_expr()
        body = self._parse_block()
        return WhileStmt(condition=cond, body=body, line=tok.line, column=tok.column)

    def _parse_for(self) -> ForStmt:
        tok = self._expect(TokenType.FOR)
        var_tok = self._expect(TokenType.IDENT, "Expected loop variable name")
        self._expect(TokenType.IN, "Expected 'in' (or localized equivalent) in for loop")
        iterable = self._parse_expr()
        body = self._parse_block()
        return ForStmt(var_name=var_tok.value, iterable=iterable, body=body, line=tok.line, column=tok.column)

    def _parse_repeat(self) -> RepeatStmt:
        tok = self._expect(TokenType.REPEAT)
        count = self._parse_expr()
        var_name = None
        if self._current().type == TokenType.IDENT:
            var_name = self._advance().value
        body = self._parse_block()
        return RepeatStmt(count=count, var_name=var_name, body=body, line=tok.line, column=tok.column)

    def _parse_funcdef(self) -> FuncDef:
        tok = self._expect(TokenType.DEF)
        name_tok = self._expect(TokenType.IDENT, "Expected function name")
        self._expect(TokenType.LPAREN, "Expected '(' after function name")
        params: List[Tuple[str, Optional[Node]]] = []
        if self._current().type != TokenType.RPAREN:
            while True:
                p_tok = self._expect(TokenType.IDENT, "Expected parameter name")
                default = None
                if self._match(TokenType.ASSIGN):
                    default = self._parse_expr()
                params.append((p_tok.value, default))
                if not self._match(TokenType.COMMA):
                    break
                if self._current().type == TokenType.RPAREN:
                    break
        self._expect(TokenType.RPAREN, "Expected ')' after parameter list")
        body = self._parse_block()
        return FuncDef(name=name_tok.value, params=params, body=body, line=tok.line, column=tok.column)

    def _parse_classdef(self) -> ClassDef:
        tok = self._expect(TokenType.CLASS)
        name_tok = self._expect(TokenType.IDENT, "Expected class name")
        body = self._parse_block()
        return ClassDef(name=name_tok.value, body=body, line=tok.line, column=tok.column)

    def _parse_try(self) -> TryExceptStmt:
        tok = self._expect(TokenType.TRY)
        try_body = self._parse_block()
        self._skip_newlines()
        self._expect(TokenType.EXCEPT, "Expected 'except' block after 'try'")
        err_name = None
        if self._current().type == TokenType.IDENT:
            err_name = self._advance().value
        except_body = self._parse_block()
        return TryExceptStmt(
            try_body=try_body, err_name=err_name, except_body=except_body, line=tok.line, column=tok.column
        )

    # --- Expressions ---

    def _parse_expr(self) -> Node:
        return self._parse_or()

    def _parse_or(self) -> Node:
        left = self._parse_and()
        while self._current().type == TokenType.OR:
            op_tok = self._advance()
            right = self._parse_and()
            left = BinaryOp(left=left, op="or", right=right, line=op_tok.line, column=op_tok.column)
        return left

    def _parse_and(self) -> Node:
        left = self._parse_not()
        while self._current().type == TokenType.AND:
            op_tok = self._advance()
            right = self._parse_not()
            left = BinaryOp(left=left, op="and", right=right, line=op_tok.line, column=op_tok.column)
        return left

    def _parse_not(self) -> Node:
        if self._current().type == TokenType.NOT:
            op_tok = self._advance()
            operand = self._parse_not()
            return UnaryOp(op="not", operand=operand, line=op_tok.line, column=op_tok.column)
        return self._parse_comparison()

    def _parse_comparison(self) -> Node:
        left = self._parse_additive()
        while True:
            tok = self._current()
            if tok.type in (TokenType.EQ, TokenType.NEQ, TokenType.LT, TokenType.GT, TokenType.LTE, TokenType.GTE):
                self._advance()
                right = self._parse_additive()
                left = BinaryOp(left=left, op=tok.value, right=right, line=tok.line, column=tok.column)
            elif tok.type == TokenType.IN:
                self._advance()
                right = self._parse_additive()
                left = BinaryOp(left=left, op="in", right=right, line=tok.line, column=tok.column)
            elif tok.type == TokenType.NOT and self._peek().type == TokenType.IN:
                self._advance()
                self._advance()
                right = self._parse_additive()
                left = BinaryOp(left=left, op="not in", right=right, line=tok.line, column=tok.column)
            else:
                break
        return left

    def _parse_additive(self) -> Node:
        left = self._parse_multiplicative()
        while self._current().type in (TokenType.PLUS, TokenType.MINUS):
            tok = self._advance()
            right = self._parse_multiplicative()
            left = BinaryOp(left=left, op=tok.value, right=right, line=tok.line, column=tok.column)
        return left

    def _parse_multiplicative(self) -> Node:
        left = self._parse_unary()
        while self._current().type in (TokenType.STAR, TokenType.SLASH, TokenType.DOUBLE_SLASH, TokenType.PERCENT):
            tok = self._advance()
            right = self._parse_unary()
            left = BinaryOp(left=left, op=tok.value, right=right, line=tok.line, column=tok.column)
        return left

    def _parse_unary(self) -> Node:
        if self._current().type in (TokenType.MINUS, TokenType.PLUS):
            tok = self._advance()
            operand = self._parse_unary()
            return UnaryOp(op=tok.value, operand=operand, line=tok.line, column=tok.column)
        return self._parse_power()

    def _parse_power(self) -> Node:
        left = self._parse_postfix()
        if self._current().type == TokenType.DOUBLE_STAR:
            tok = self._advance()
            right = self._parse_unary()
            return BinaryOp(left=left, op="**", right=right, line=tok.line, column=tok.column)
        return left

    def _parse_postfix(self) -> Node:
        node = self._parse_primary()
        while True:
            tok = self._current()
            if tok.type == TokenType.LPAREN:
                self._advance()
                args: List[Node] = []
                kwargs: List[Tuple[str, Node]] = []
                if self._current().type != TokenType.RPAREN:
                    while True:
                        if self._current().type == TokenType.IDENT and self._peek().type == TokenType.ASSIGN:
                            kw_name = self._advance().value
                            self._advance()  # '='
                            kw_val = self._parse_expr()
                            kwargs.append((kw_name, kw_val))
                        else:
                            args.append(self._parse_expr())
                        if not self._match(TokenType.COMMA):
                            break
                        if self._current().type == TokenType.RPAREN:
                            break
                self._expect(TokenType.RPAREN, "Expected ')' after call arguments")
                node = CallExpr(callee=node, args=args, kwargs=kwargs, line=tok.line, column=tok.column)
            elif tok.type == TokenType.LBRACKET:
                self._advance()
                node = self._parse_index_or_slice(node, tok)
            elif tok.type == TokenType.DOT:
                self._advance()
                attr_tok = self._expect(TokenType.IDENT, "Expected attribute name after '.'")
                node = AttrExpr(target=node, attr=attr_tok.value, line=tok.line, column=tok.column)
            else:
                break
        return node

    def _parse_index_or_slice(self, target: Node, bracket_tok: Token) -> Node:
        start = None
        if self._current().type != TokenType.COLON:
            start = self._parse_expr()
        if not self._match(TokenType.COLON):
            self._expect(TokenType.RBRACKET, "Expected ']' after index")
            return IndexExpr(target=target, index=start, line=bracket_tok.line, column=bracket_tok.column)

        stop = None
        if self._current().type not in (TokenType.COLON, TokenType.RBRACKET):
            stop = self._parse_expr()

        step = None
        if self._match(TokenType.COLON):
            if self._current().type != TokenType.RBRACKET:
                step = self._parse_expr()

        self._expect(TokenType.RBRACKET, "Expected ']' after slice")
        return SliceExpr(
            target=target, start=start, stop=stop, step=step, line=bracket_tok.line, column=bracket_tok.column
        )

    def _parse_primary(self) -> Node:
        tok = self._current()
        if tok.type == TokenType.NUMBER:
            self._advance()
            return Literal(value=tok.value, line=tok.line, column=tok.column)
        if tok.type == TokenType.STRING:
            self._advance()
            if tok.raw.startswith(("f'", 'f"', "F'", 'F"')):
                return self._parse_fstring(tok)
            return Literal(value=tok.value, line=tok.line, column=tok.column)
        if tok.type in (TokenType.TRUE, TokenType.FALSE, TokenType.NONE):
            self._advance()
            return Literal(value=tok.value, line=tok.line, column=tok.column)
        if tok.type == TokenType.IDENT:
            self._advance()
            # Paren-free `ask "Prompt"` / `puchho "Naam?"`
            if tok.value in ("ask", "puchho", "पूछो") and self._current().type == TokenType.STRING:
                prompt_node = self._parse_primary()
                return CallExpr(
                    callee=Identifier(name=tok.value, line=tok.line, column=tok.column),
                    args=[prompt_node],
                    kwargs=[],
                    line=tok.line,
                    column=tok.column,
                )
            return Identifier(name=tok.value, line=tok.line, column=tok.column)
        if tok.type == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expr()
            self._expect(TokenType.RPAREN, "Expected ')'")
            return expr
        if tok.type == TokenType.LBRACKET:
            return self._parse_list()
        if tok.type == TokenType.LBRACE:
            return self._parse_dict()

        raise ParserError(
            f"Unexpected token {tok.raw or tok.value!r}",
            tok.line,
            tok.column,
            self.source,
        )

    def _parse_list(self) -> Node:
        tok = self._expect(TokenType.LBRACKET)
        elements: List[Node] = []
        if self._current().type != TokenType.RBRACKET:
            first = self._parse_expr()
            # List comprehension: [expr for var in iterable (if cond)?]
            if self._match(TokenType.FOR):
                var_tok = self._expect(TokenType.IDENT, "Expected loop variable in list comprehension")
                self._expect(TokenType.IN, "Expected 'in' in list comprehension")
                iterable = self._parse_expr()
                cond = None
                if self._match(TokenType.IF):
                    cond = self._parse_expr()
                self._expect(TokenType.RBRACKET, "Expected ']' after list comprehension")
                return ListCompExpr(
                    expr=first,
                    var_name=var_tok.value,
                    iterable=iterable,
                    condition=cond,
                    line=tok.line,
                    column=tok.column,
                )
            elements.append(first)
            if self._match(TokenType.COMMA):
                if self._current().type != TokenType.RBRACKET:
                    while True:
                        elements.append(self._parse_expr())
                        if not self._match(TokenType.COMMA):
                            break
                        if self._current().type == TokenType.RBRACKET:
                            break
        self._expect(TokenType.RBRACKET, "Expected ']' after list")
        return ListExpr(elements=elements, line=tok.line, column=tok.column)

    def _parse_dict(self) -> DictExpr:
        tok = self._expect(TokenType.LBRACE)
        pairs: List[Tuple[Node, Node]] = []
        if self._current().type != TokenType.RBRACE:
            while True:
                key = self._parse_expr()
                self._expect(TokenType.COLON, "Expected ':' in dictionary literal")
                val = self._parse_expr()
                pairs.append((key, val))
                if not self._match(TokenType.COMMA):
                    break
                if self._current().type == TokenType.RBRACE:
                    break
        self._expect(TokenType.RBRACE, "Expected '}' after dictionary")
        return DictExpr(pairs=pairs, line=tok.line, column=tok.column)

    def _parse_fstring(self, tok: Token) -> FStringExpr:
        from .lexer import Lexer

        text = tok.value
        parts = []
        i = 0
        buf = []
        while i < len(text):
            ch = text[i]
            if ch == "{":
                if i + 1 < len(text) and text[i + 1] == "{":
                    buf.append("{")
                    i += 2
                    continue
                if buf:
                    parts.append("".join(buf))
                    buf = []
                end = text.find("}", i + 1)
                if end == -1:
                    raise ParserError("Unclosed '{' in f-string", tok.line, tok.column, self.source)
                expr_src = text[i + 1 : end]
                sub_tokens = Lexer(expr_src, self.keywords).tokenize()
                sub_parser = Parser(sub_tokens, expr_src, self.keywords)
                parts.append(sub_parser._parse_expr())
                i = end + 1
            elif ch == "}" and i + 1 < len(text) and text[i + 1] == "}":
                buf.append("}")
                i += 2
            else:
                buf.append(ch)
                i += 1
        if buf:
            parts.append("".join(buf))
        return FStringExpr(parts=parts, line=tok.line, column=tok.column)
