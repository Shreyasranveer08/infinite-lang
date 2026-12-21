"""AST node definitions for Infinite Language."""

from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple


@dataclass
class Node:
    line: int = 0
    column: int = 0


# --- Statements ---


@dataclass
class Program(Node):
    statements: List[Node] = field(default_factory=list)


@dataclass
class ExprStmt(Node):
    expr: Node = None


@dataclass
class AssignStmt(Node):
    name: str = ""
    value: Node = None
    op: str = "="  # "=", "+=", "-=", "*=", "/=", "%="


@dataclass
class IndexAssignStmt(Node):
    target: Node = None
    index: Node = None
    value: Node = None
    op: str = "="


@dataclass
class IfStmt(Node):
    branches: List[Tuple[Node, List[Node]]] = field(default_factory=list)
    else_body: Optional[List[Node]] = None


@dataclass
class WhileStmt(Node):
    condition: Node = None
    body: List[Node] = field(default_factory=list)


@dataclass
class ForStmt(Node):
    var_name: str = ""
    iterable: Node = None
    body: List[Node] = field(default_factory=list)


@dataclass
class RepeatStmt(Node):
    count: Node = None
    var_name: Optional[str] = None
    body: List[Node] = field(default_factory=list)


@dataclass
class FuncDef(Node):
    name: str = ""
    params: List[Tuple[str, Optional[Node]]] = field(default_factory=list)
    body: List[Node] = field(default_factory=list)


@dataclass
class ClassDef(Node):
    name: str = ""
    body: List[Node] = field(default_factory=list)


@dataclass
class ReturnStmt(Node):
    value: Optional[Node] = None


@dataclass
class BreakStmt(Node):
    pass


@dataclass
class ContinueStmt(Node):
    pass


@dataclass
class PassStmt(Node):
    pass


@dataclass
class TryExceptStmt(Node):
    try_body: List[Node] = field(default_factory=list)
    err_name: Optional[str] = None
    except_body: List[Node] = field(default_factory=list)


@dataclass
class ImportStmt(Node):
    module_name: str = ""


# --- Expressions ---


@dataclass
class Literal(Node):
    value: Any = None


@dataclass
class FStringExpr(Node):
    parts: List[Any] = field(default_factory=list)  # list of str or Node


@dataclass
class Identifier(Node):
    name: str = ""


@dataclass
class ListExpr(Node):
    elements: List[Node] = field(default_factory=list)


@dataclass
class ListCompExpr(Node):
    expr: Node = None
    var_name: str = ""
    iterable: Node = None
    condition: Optional[Node] = None


@dataclass
class DictExpr(Node):
    pairs: List[Tuple[Node, Node]] = field(default_factory=list)


@dataclass
class UnaryOp(Node):
    op: str = ""
    operand: Node = None


@dataclass
class BinaryOp(Node):
    left: Node = None
    op: str = ""
    right: Node = None


@dataclass
class CallExpr(Node):
    callee: Node = None
    args: List[Node] = field(default_factory=list)
    kwargs: List[Tuple[str, Node]] = field(default_factory=list)


@dataclass
class IndexExpr(Node):
    target: Node = None
    index: Node = None


@dataclass
class SliceExpr(Node):
    target: Node = None
    start: Optional[Node] = None
    stop: Optional[Node] = None
    step: Optional[Node] = None


@dataclass
class AttrExpr(Node):
    target: Node = None
    attr: str = ""
