"""Stack-based bytecode compiler and disassembler for Infinite Language."""

from dataclasses import dataclass, field
from typing import Any, List, Optional

from .ast_nodes import (
    AssignStmt,
    AttrExpr,
    BinaryOp,
    BreakStmt,
    CallExpr,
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


@dataclass
class Instruction:
    opcode: str
    arg: Any = None
    line: int = 0


@dataclass
class CodeObject:
    name: str
    instructions: List[Instruction] = field(default_factory=list)
    constants: List[Any] = field(default_factory=list)

    def disassemble(self) -> str:
        lines = [f"=== CODE {self.name} ({len(self.instructions)} instructions) ==="]
        for idx, ins in enumerate(self.instructions):
            arg_str = f" {ins.arg!r}" if ins.arg is not None else ""
            line_str = f"L{ins.line:<3}" if ins.line else "    "
            lines.append(f"  {idx:04d}  {line_str}  {ins.opcode:<18}{arg_str}")
        return "\n".join(lines)


class BytecodeCompiler:
    """Compiles an Infinite AST into inspectable stack-machine bytecode."""

    def __init__(self, name: str = "<module>"):
        self.code = CodeObject(name=name)
        self._tmp_counter = 0

    def emit(self, opcode: str, arg: Any = None, line: int = 0) -> int:
        idx = len(self.code.instructions)
        self.code.instructions.append(Instruction(opcode, arg, line))
        return idx

    def patch_jump(self, instr_idx: int, target: int) -> None:
        self.code.instructions[instr_idx].arg = target

    def add_const(self, value: Any) -> Any:
        if value not in self.code.constants:
            self.code.constants.append(value)
        return value

    def compile(self, program: Program) -> CodeObject:
        for stmt in program.statements:
            self._compile_stmt(stmt)
        self.emit("LOAD_CONST", None)
        self.emit("RETURN_VALUE")
        return self.code

    def _compile_stmt(self, node: Node) -> None:
        line = node.line
        if isinstance(node, ExprStmt):
            self._compile_expr(node.expr)
            self.emit("POP_TOP", line=line)
        elif isinstance(node, AssignStmt):
            if node.op == "=":
                self._compile_expr(node.value)
            else:
                self.emit("LOAD_NAME", node.name, line)
                self._compile_expr(node.value)
                self.emit("BINARY_OP", node.op[:-1], line)
            self.emit("STORE_NAME", node.name, line)
        elif isinstance(node, IndexAssignStmt):
            self._compile_expr(node.target)
            self._compile_expr(node.index)
            self._compile_expr(node.value)
            self.emit("STORE_SUBSCR", node.op, line)
        elif isinstance(node, IfStmt):
            end_jumps: List[int] = []
            for cond, body in node.branches:
                self._compile_expr(cond)
                jf = self.emit("JUMP_IF_FALSE", 0, cond.line)
                for s in body:
                    self._compile_stmt(s)
                end_jumps.append(self.emit("JUMP", 0, line))
                self.patch_jump(jf, len(self.code.instructions))
            if node.else_body:
                for s in node.else_body:
                    self._compile_stmt(s)
            end = len(self.code.instructions)
            for j in end_jumps:
                self.patch_jump(j, end)
        elif isinstance(node, WhileStmt):
            loop_start = len(self.code.instructions)
            self._compile_expr(node.condition)
            jf = self.emit("JUMP_IF_FALSE", 0, line)
            for s in node.body:
                self._compile_stmt(s)
            self.emit("JUMP", loop_start, line)
            self.patch_jump(jf, len(self.code.instructions))
        elif isinstance(node, ForStmt):
            self._compile_expr(node.iterable)
            self.emit("GET_ITER", line=line)
            loop_start = len(self.code.instructions)
            for_iter = self.emit("FOR_ITER", 0, line)
            self.emit("STORE_NAME", node.var_name, line)
            for s in node.body:
                self._compile_stmt(s)
            self.emit("JUMP", loop_start, line)
            self.patch_jump(for_iter, len(self.code.instructions))
        elif isinstance(node, RepeatStmt):
            self._tmp_counter += 1
            counter_var = node.var_name or f"__rep_{self._tmp_counter}"
            self.emit("LOAD_CONST", 0, line)
            self.emit("STORE_NAME", counter_var, line)
            loop_start = len(self.code.instructions)
            self.emit("LOAD_NAME", counter_var, line)
            self._compile_expr(node.count)
            self.emit("BINARY_OP", "<", line)
            jf = self.emit("JUMP_IF_FALSE", 0, line)
            for s in node.body:
                self._compile_stmt(s)
            self.emit("LOAD_NAME", counter_var, line)
            self.emit("LOAD_CONST", 1, line)
            self.emit("BINARY_OP", "+", line)
            self.emit("STORE_NAME", counter_var, line)
            self.emit("JUMP", loop_start, line)
            self.patch_jump(jf, len(self.code.instructions))
        elif isinstance(node, FuncDef):
            sub = BytecodeCompiler(name=node.name)
            for s in node.body:
                sub._compile_stmt(s)
            sub.emit("LOAD_CONST", None)
            sub.emit("RETURN_VALUE")
            self.emit("MAKE_FUNCTION", f"{node.name}({', '.join(p for p, _ in node.params)})", line)
            self.emit("STORE_NAME", node.name, line)
            self.code.constants.append(sub.code)
        elif isinstance(node, ReturnStmt):
            if node.value is not None:
                self._compile_expr(node.value)
            else:
                self.emit("LOAD_CONST", None, line)
            self.emit("RETURN_VALUE", line=line)
        elif isinstance(node, BreakStmt):
            self.emit("BREAK_LOOP", line=line)
        elif isinstance(node, ContinueStmt):
            self.emit("CONTINUE_LOOP", line=line)
        elif isinstance(node, PassStmt):
            self.emit("NOP", line=line)
        elif isinstance(node, TryExceptStmt):
            self.emit("SETUP_TRY", line=line)
            for s in node.try_body:
                self._compile_stmt(s)
            self.emit("SETUP_EXCEPT", node.err_name, line)
            for s in node.except_body:
                self._compile_stmt(s)
            self.emit("END_TRY", line=line)
        elif isinstance(node, ImportStmt):
            self.emit("IMPORT_NAME", node.module_name, line)
            self.emit("STORE_NAME", node.module_name, line)

    def _compile_expr(self, node: Node) -> None:
        line = node.line
        if isinstance(node, Literal):
            self.add_const(node.value)
            self.emit("LOAD_CONST", node.value, line)
        elif isinstance(node, Identifier):
            self.emit("LOAD_NAME", node.name, line)
        elif isinstance(node, FStringExpr):
            for part in node.parts:
                if isinstance(part, str):
                    self.emit("LOAD_CONST", part, line)
                else:
                    self._compile_expr(part)
                    self.emit("FORMAT_VALUE", line=line)
            self.emit("BUILD_STRING", len(node.parts), line)
        elif isinstance(node, ListExpr):
            for el in node.elements:
                self._compile_expr(el)
            self.emit("BUILD_LIST", len(node.elements), line)
        elif isinstance(node, DictExpr):
            for k, v in node.pairs:
                self._compile_expr(k)
                self._compile_expr(v)
            self.emit("BUILD_DICT", len(node.pairs), line)
        elif isinstance(node, UnaryOp):
            self._compile_expr(node.operand)
            self.emit("UNARY_OP", node.op, line)
        elif isinstance(node, BinaryOp):
            self._compile_expr(node.left)
            self._compile_expr(node.right)
            self.emit("BINARY_OP", node.op, line)
        elif isinstance(node, CallExpr):
            self._compile_expr(node.callee)
            for a in node.args:
                self._compile_expr(a)
            for k, v in node.kwargs:
                self._compile_expr(v)
            self.emit("CALL_FUNCTION", len(node.args) + len(node.kwargs), line)
        elif isinstance(node, IndexExpr):
            self._compile_expr(node.target)
            self._compile_expr(node.index)
            self.emit("BINARY_SUBSCR", line=line)
        elif isinstance(node, SliceExpr):
            self._compile_expr(node.target)
            for part in (node.start, node.stop, node.step):
                if part is not None:
                    self._compile_expr(part)
                else:
                    self.emit("LOAD_CONST", None, line)
            self.emit("BUILD_SLICE", line=line)
        elif isinstance(node, AttrExpr):
            self._compile_expr(node.target)
            self.emit("LOAD_ATTR", node.attr, line)


def disassemble_program(program: Program, name: str = "<module>") -> str:
    """Compile a program and return its full disassembly (including nested functions)."""
    compiler = BytecodeCompiler(name=name)
    top = compiler.compile(program)
    sections = [top.disassemble()]
    for const in top.constants:
        if isinstance(const, CodeObject):
            sections.append(const.disassemble())
    return "\n\n".join(sections)
