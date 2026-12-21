"""Tree-walking interpreter for Infinite Language."""

import json
import math
import random
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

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
from .errors import InfiniteRuntimeError
from .stdlib import STDLIB_MODULES


class _ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


class Environment:
    """Lexical scope supporting closures and nested blocks."""

    def __init__(self, parent: Optional["Environment"] = None):
        self.values: Dict[str, Any] = {}
        self.parent = parent

    def get(self, name: str) -> Any:
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise KeyError(name)

    def set(self, name: str, value: Any) -> None:
        self.values[name] = value

    def update_existing_or_set(self, name: str, value: Any) -> None:
        if name in self.values:
            self.values[name] = value
            return
        if self.parent is not None and self.parent._has(name):
            self.parent.update_existing_or_set(name, value)
            return
        self.values[name] = value

    def _has(self, name: str) -> bool:
        if name in self.values:
            return True
        if self.parent is not None:
            return self.parent._has(name)
        return False


class InfiniteFunction:
    """User-defined function with closure support and default arguments."""

    def __init__(self, decl: FuncDef, closure: Environment):
        self.decl = decl
        self.closure = closure

    def __call__(self, interpreter: "Interpreter", args: List[Any], kwargs: Dict[str, Any], node: Node) -> Any:
        call_env = Environment(parent=self.closure)
        params = self.decl.params

        if len(args) > len(params):
            raise InfiniteRuntimeError(
                f"Function '{self.decl.name}' takes at most {len(params)} arguments, got {len(args)}",
                node.line,
                node.column,
                interpreter.source,
            )

        for i, (p_name, default_node) in enumerate(params):
            if i < len(args):
                call_env.set(p_name, args[i])
            elif p_name in kwargs:
                call_env.set(p_name, kwargs.pop(p_name))
            elif default_node is not None:
                call_env.set(p_name, interpreter._eval(default_node, self.closure))
            else:
                raise InfiniteRuntimeError(
                    f"Function '{self.decl.name}' missing required argument '{p_name}'",
                    node.line,
                    node.column,
                    interpreter.source,
                )

        if kwargs:
            unexpected = next(iter(kwargs))
            raise InfiniteRuntimeError(
                f"Function '{self.decl.name}' got unexpected keyword argument '{unexpected}'",
                node.line,
                node.column,
                interpreter.source,
            )

        try:
            interpreter._exec_block(self.decl.body, call_env)
        except _ReturnSignal as sig:
            return sig.value
        return None

    def __repr__(self) -> str:
        return f"<function {self.decl.name}>"


class BuiltinFunction:
    def __init__(self, name: str, fn: Callable):
        self.name = name
        self.fn = fn

    def __repr__(self) -> str:
        return f"<builtin {self.name}>"


class InfiniteInstance:
    """Object instance of an InfiniteClass."""

    def __init__(self, klass: "InfiniteClass"):
        self.__klass__ = klass
        self.__fields__: Dict[str, Any] = {}

    def get_attr(self, name: str, interpreter: "Interpreter", node: Node) -> Any:
        if name in self.__fields__:
            return self.__fields__[name]
        if name in self.__klass__.methods:
            method = self.__klass__.methods[name]
            def _bound(*args, **kwargs):
                return method(interpreter, [self] + list(args), kwargs, node)
            return _bound
        raise InfiniteRuntimeError(
            f"'{self.__klass__.name}' object has no attribute '{name}'",
            node.line,
            node.column,
            interpreter.source,
        )

    def __repr__(self) -> str:
        return f"<{self.__klass__.name} object>"


class InfiniteClass:
    """User-defined class supporting init/__init__ and bound methods."""

    def __init__(self, name: str, methods: Dict[str, InfiniteFunction]):
        self.name = name
        self.methods = methods

    def __call__(self, interpreter: "Interpreter", args: List[Any], kwargs: Dict[str, Any], node: Node) -> InfiniteInstance:
        inst = InfiniteInstance(self)
        ctor = self.methods.get("init") or self.methods.get("__init__")
        if ctor is not None:
            ctor(interpreter, [inst] + args, kwargs, node)
        return inst

    def __repr__(self) -> str:
        return f"<class '{self.name}'>"


def _format_value(val: Any) -> str:
    if val is None:
        return "None"
    if isinstance(val, bool):
        return "True" if val else "False"
    return str(val)


class InfiniteModule:
    """Namespace object representing an imported local `.inf` file."""

    def __init__(self, name: str, env: Environment):
        self.__mod_name = name
        for k, v in env.values.items():
            if not k.startswith("_"):
                setattr(self, k, v)

    def __repr__(self) -> str:
        return f"<module '{self.__mod_name}'>"


SAFE_MODULES = {
    "math": math,
    "random": random,
    "time": time,
    "json": json,
    **STDLIB_MODULES,
}


class Interpreter:
    """Executes Infinite Language AST nodes."""

    def __init__(
        self,
        builtin_aliases: Optional[Dict[str, str]] = None,
        source: str = "",
        output_fn: Optional[Callable[[str], None]] = None,
        base_dir: Optional[Path] = None,
        kw_map: Optional[dict] = None,
    ):
        self.source = source
        self.output_fn = output_fn or print
        self.builtin_aliases = builtin_aliases or {}
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()
        self.kw_map = kw_map
        self.global_env = Environment()
        self.builtins_canonical: Dict[str, BuiltinFunction] = {}
        self._install_builtins()
        if builtin_aliases:
            for alias, canonical in builtin_aliases.items():
                if canonical in self.builtins_canonical:
                    self.global_env.set(alias, self.builtins_canonical[canonical])

    def _install_builtins(self) -> None:
        def _inf_print(*args, sep=" ", end="\n"):
            text = sep.join(_format_value(a) for a in args)
            if self.output_fn is print:
                print(text, end=end)
            else:
                self.output_fn(text + ("" if end == "" else end))
            return None

        def _inf_type(val):
            if val is None:
                return "none"
            if isinstance(val, bool):
                return "bool"
            if isinstance(val, int):
                return "int"
            if isinstance(val, float):
                return "float"
            if isinstance(val, str):
                return "str"
            if isinstance(val, list):
                return "list"
            if isinstance(val, dict):
                return "dict"
            if isinstance(val, (InfiniteFunction, BuiltinFunction)):
                return "function"
            return type(val).__name__

        def _inf_append(lst, item):
            if not isinstance(lst, list):
                raise TypeError("append() expects a list as first argument")
            lst.append(item)
            return lst

        def _inf_range(*args):
            return list(range(*args))

        def _inf_zip(*args):
            return [list(t) for t in zip(*args)]

        def _inf_enumerate(it, start=0):
            return [[i, v] for i, v in enumerate(it, start=start)]

        def _inf_reversed(it):
            return list(reversed(it))

        mapping = {
            "print": _inf_print,
            "input": input,
            "len": len,
            "range": _inf_range,
            "type": _inf_type,
            "int": int,
            "float": float,
            "str": _format_value,
            "bool": bool,
            "list": list,
            "dict": dict,
            "abs": abs,
            "min": min,
            "max": max,
            "sum": sum,
            "round": round,
            "sorted": sorted,
            "reversed": _inf_reversed,
            "enumerate": _inf_enumerate,
            "zip": _inf_zip,
            "append": _inf_append,
        }
        for name, fn in mapping.items():
            b = BuiltinFunction(name, fn)
            self.builtins_canonical[name] = b
            self.global_env.set(name, b)

    def execute(self, program: Program) -> Any:
        last = None
        for stmt in program.statements:
            last = self._exec(stmt, self.global_env)
        return last

    def _exec_block(self, stmts: List[Node], env: Environment) -> Any:
        last = None
        for stmt in stmts:
            last = self._exec(stmt, env)
        return last

    def _apply_aug_op(self, old: Any, new: Any, op: str, node: Node) -> Any:
        if op == "=":
            return new
        bin_op = op[:-1]
        return self._binary_op(old, bin_op, new, node)

    def _exec(self, node: Node, env: Environment) -> Any:
        if isinstance(node, ExprStmt):
            return self._eval(node.expr, env)

        if isinstance(node, AssignStmt):
            val = self._eval(node.value, env)
            if node.op == "=":
                env.update_existing_or_set(node.name, val) if env.parent is None else env.set(node.name, val)
            else:
                try:
                    old = env.get(node.name)
                except KeyError:
                    raise InfiniteRuntimeError(
                        f"Variable '{node.name}' is not defined",
                        node.line,
                        node.column,
                        self.source,
                    )
                env.update_existing_or_set(node.name, self._apply_aug_op(old, val, node.op, node))
            return None

        if isinstance(node, IndexAssignStmt):
            target = self._eval(node.target, env)
            idx = self._eval(node.index, env)
            val = self._eval(node.value, env)
            try:
                if isinstance(target, InfiniteInstance):
                    if node.op != "=":
                        old = target.__fields__.get(idx)
                        val = self._apply_aug_op(old, val, node.op, node)
                    target.__fields__[idx] = val
                else:
                    if node.op != "=":
                        val = self._apply_aug_op(target[idx], val, node.op, node)
                    target[idx] = val
            except Exception as exc:
                raise InfiniteRuntimeError(str(exc), node.line, node.column, self.source)
            return None

        if isinstance(node, IfStmt):
            for cond, body in node.branches:
                if self._is_truthy(self._eval(cond, env)):
                    return self._exec_block(body, env)
            if node.else_body is not None:
                return self._exec_block(node.else_body, env)
            return None

        if isinstance(node, WhileStmt):
            while self._is_truthy(self._eval(node.condition, env)):
                try:
                    self._exec_block(node.body, env)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    continue
            return None

        if isinstance(node, ForStmt):
            iterable = self._eval(node.iterable, env)
            try:
                iterator = iter(iterable)
            except TypeError:
                raise InfiniteRuntimeError(
                    f"Value of type '{type(iterable).__name__}' is not iterable",
                    node.line,
                    node.column,
                    self.source,
                )
            for item in iterator:
                env.set(node.var_name, item)
                try:
                    self._exec_block(node.body, env)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    continue
            return None

        if isinstance(node, RepeatStmt):
            count = self._eval(node.count, env)
            if not isinstance(count, int) or isinstance(count, bool):
                raise InfiniteRuntimeError(
                    f"repeat expects an integer count, got {type(count).__name__}",
                    node.line,
                    node.column,
                    self.source,
                )
            for idx in range(count):
                if node.var_name:
                    env.set(node.var_name, idx)
                try:
                    self._exec_block(node.body, env)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    continue
            return None

        if isinstance(node, FuncDef):
            fn = InfiniteFunction(node, env)
            env.set(node.name, fn)
            return None

        if isinstance(node, ClassDef):
            class_env = Environment(parent=env)
            methods: Dict[str, InfiniteFunction] = {}
            for stmt in node.body:
                if isinstance(stmt, FuncDef):
                    fn = InfiniteFunction(stmt, env)
                    methods[stmt.name] = fn
                    class_env.set(stmt.name, fn)
            env.set(node.name, InfiniteClass(node.name, methods))
            return None

        if isinstance(node, ReturnStmt):
            val = self._eval(node.value, env) if node.value is not None else None
            raise _ReturnSignal(val)

        if isinstance(node, BreakStmt):
            raise _BreakSignal()

        if isinstance(node, ContinueStmt):
            raise _ContinueSignal()

        if isinstance(node, PassStmt):
            return None

        if isinstance(node, TryExceptStmt):
            try:
                return self._exec_block(node.try_body, env)
            except InfiniteRuntimeError as err:
                if node.err_name:
                    env.set(node.err_name, err.message)
                return self._exec_block(node.except_body, env)

        if isinstance(node, ImportStmt):
            mod = SAFE_MODULES.get(node.module_name)
            if mod is not None:
                env.set(node.module_name, mod)
                return None

            # Try loading a local `<module_name>.inf` file
            candidates = [
                self.base_dir / f"{node.module_name}.inf",
                Path.cwd() / f"{node.module_name}.inf",
            ]
            for mod_path in candidates:
                if mod_path.exists() and mod_path.is_file():
                    from .i18n import LanguageRegistry
                    from .lexer import Lexer
                    from .parser import Parser

                    mod_src = mod_path.read_text(encoding="utf-8")
                    kw_map = self.kw_map
                    aliases = self.builtin_aliases
                    if kw_map is None:
                        kw_map, aliases = LanguageRegistry().build_tables(None)
                    print_names = {k for k, v in aliases.items() if v == "print"} | {"print"}
                    tokens = Lexer(mod_src, kw_map).tokenize()
                    prog = Parser(tokens, mod_src, kw_map, print_names=print_names).parse()
                    sub_interp = Interpreter(
                        builtin_aliases=aliases,
                        source=mod_src,
                        output_fn=self.output_fn,
                        base_dir=mod_path.parent,
                        kw_map=kw_map,
                    )
                    sub_interp.execute(prog)
                    env.set(node.module_name, InfiniteModule(node.module_name, sub_interp.global_env))
                    return None

            raise InfiniteRuntimeError(
                f"Module '{node.module_name}' not found (stdlib: {', '.join(sorted(SAFE_MODULES))}, or place '{node.module_name}.inf' nearby)",
                node.line,
                node.column,
                self.source,
            )

        raise InfiniteRuntimeError(f"Unknown statement: {type(node).__name__}", node.line, node.column, self.source)

    def _is_truthy(self, val: Any) -> bool:
        return bool(val)

    def _eval(self, node: Node, env: Environment) -> Any:
        if isinstance(node, Literal):
            return node.value

        if isinstance(node, FStringExpr):
            out = []
            for part in node.parts:
                if isinstance(part, str):
                    out.append(part)
                else:
                    out.append(_format_value(self._eval(part, env)))
            return "".join(out)

        if isinstance(node, Identifier):
            try:
                return env.get(node.name)
            except KeyError:
                raise InfiniteRuntimeError(
                    f"Name '{node.name}' is not defined",
                    node.line,
                    node.column,
                    self.source,
                )

        if isinstance(node, ListExpr):
            return [self._eval(el, env) for el in node.elements]

        if isinstance(node, ListCompExpr):
            iterable = self._eval(node.iterable, env)
            result = []
            comp_env = Environment(parent=env)
            for item in iterable:
                comp_env.set(node.var_name, item)
                if node.condition is None or self._is_truthy(self._eval(node.condition, comp_env)):
                    result.append(self._eval(node.expr, comp_env))
            return result

        if isinstance(node, DictExpr):
            d = {}
            for k, v in node.pairs:
                d[self._eval(k, env)] = self._eval(v, env)
            return d

        if isinstance(node, UnaryOp):
            val = self._eval(node.operand, env)
            if node.op == "-":
                return -val
            if node.op == "+":
                return +val
            if node.op == "not":
                return not self._is_truthy(val)

        if isinstance(node, BinaryOp):
            if node.op == "and":
                left = self._eval(node.left, env)
                return self._eval(node.right, env) if self._is_truthy(left) else left
            if node.op == "or":
                left = self._eval(node.left, env)
                return left if self._is_truthy(left) else self._eval(node.right, env)
            left = self._eval(node.left, env)
            right = self._eval(node.right, env)
            return self._binary_op(left, node.op, right, node)

        if isinstance(node, IndexExpr):
            target = self._eval(node.target, env)
            idx = self._eval(node.index, env)
            try:
                return target[idx]
            except Exception as exc:
                raise InfiniteRuntimeError(str(exc), node.line, node.column, self.source)

        if isinstance(node, SliceExpr):
            target = self._eval(node.target, env)
            start = self._eval(node.start, env) if node.start is not None else None
            stop = self._eval(node.stop, env) if node.stop is not None else None
            step = self._eval(node.step, env) if node.step is not None else None
            try:
                return target[slice(start, stop, step)]
            except Exception as exc:
                raise InfiniteRuntimeError(str(exc), node.line, node.column, self.source)

        if isinstance(node, AttrExpr):
            target = self._eval(node.target, env)
            if isinstance(target, InfiniteInstance):
                return target.get_attr(node.attr, self, node)
            if not hasattr(target, node.attr) or node.attr.startswith("_"):
                raise InfiniteRuntimeError(
                    f"'{type(target).__name__}' object has no attribute '{node.attr}'",
                    node.line,
                    node.column,
                    self.source,
                )
            return getattr(target, node.attr)

        if isinstance(node, CallExpr):
            callee = self._eval(node.callee, env)
            args = [self._eval(a, env) for a in node.args]
            kwargs = {k: self._eval(v, env) for k, v in node.kwargs}
            try:
                if isinstance(callee, InfiniteFunction):
                    return callee(self, args, kwargs, node)
                if isinstance(callee, InfiniteClass):
                    return callee(self, args, kwargs, node)
                if isinstance(callee, BuiltinFunction):
                    return callee.fn(*args, **kwargs)
                if callable(callee):
                    return callee(*args, **kwargs)
            except InfiniteRuntimeError:
                raise
            except Exception as exc:
                raise InfiniteRuntimeError(str(exc), node.line, node.column, self.source)
            raise InfiniteRuntimeError(
                f"Object of type '{type(callee).__name__}' is not callable",
                node.line,
                node.column,
                self.source,
            )

        raise InfiniteRuntimeError(f"Unknown expression: {type(node).__name__}", node.line, node.column, self.source)

    def _binary_op(self, left: Any, op: str, right: Any, node: Node) -> Any:
        try:
            if op == "+":
                if isinstance(left, str) and not isinstance(right, str):
                    return left + _format_value(right)
                if isinstance(right, str) and not isinstance(left, str):
                    return _format_value(left) + right
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                return left / right
            if op == "//":
                return left // right
            if op == "%":
                return left % right
            if op == "**":
                return left ** right
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            if op == ">=":
                return left >= right
            if op == "in":
                return left in right
            if op == "not in":
                return left not in right
        except ZeroDivisionError:
            raise InfiniteRuntimeError("Division by zero", node.line, node.column, self.source)
        except Exception as exc:
            raise InfiniteRuntimeError(str(exc), node.line, node.column, self.source)
        raise InfiniteRuntimeError(f"Unsupported operator '{op}'", node.line, node.column, self.source)
