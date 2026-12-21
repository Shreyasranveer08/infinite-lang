"""Real stack-based Bytecode Virtual Machine for Infinite Language v4.0."""

import json
import math
import random
import time
from typing import Any, Callable, Dict, List, Optional

from .compiler import CodeObject
from .errors import InfiniteRuntimeError
from .stdlib import STDLIB_MODULES

_VM_MODULES = {
    "math": math,
    "random": random,
    "time": time,
    "json": json,
    **STDLIB_MODULES,
}


def _fmt(val: Any) -> str:
    if val is None:
        return "None"
    if isinstance(val, bool):
        return "True" if val else "False"
    return str(val)


class InfiniteVM:
    """Executes compiled Infinite `CodeObject` bytecode on a stack machine."""

    def __init__(
        self,
        builtin_aliases: Optional[Dict[str, str]] = None,
        output_fn: Optional[Callable[[str], None]] = None,
    ):
        self.output_fn = output_fn or print
        self.globals: Dict[str, Any] = {}
        self._install_builtins(builtin_aliases or {})

    def _install_builtins(self, aliases: Dict[str, str]) -> None:
        def _vm_print(*args):
            text = " ".join(_fmt(a) for a in args)
            if self.output_fn is print:
                print(text)
            else:
                self.output_fn(text + "\n")
            return None

        builtins = {
            "print": _vm_print,
            "input": input,
            "len": len,
            "range": lambda *a: list(range(*a)),
            "int": int,
            "float": float,
            "str": _fmt,
            "bool": bool,
            "list": list,
            "dict": dict,
            "abs": abs,
            "min": min,
            "max": max,
            "sum": sum,
            "round": round,
            "sorted": sorted,
        }
        self.globals.update(builtins)
        for alias, can in aliases.items():
            if can in builtins:
                self.globals[alias] = builtins[can]

    def run(self, code: CodeObject) -> Any:
        stack: List[Any] = []
        iters: List[Any] = []
        ip = 0
        instrs = code.instructions

        while ip < len(instrs):
            ins = instrs[ip]
            op, arg, line = ins.opcode, ins.arg, ins.line
            ip += 1

            if op == "NOP" or op == "POP_TOP":
                if op == "POP_TOP" and stack:
                    stack.pop()
            elif op == "LOAD_CONST":
                stack.append(arg)
            elif op == "LOAD_NAME":
                if arg not in self.globals:
                    raise InfiniteRuntimeError(f"Name '{arg}' is not defined", line, 1)
                stack.append(self.globals[arg])
            elif op == "STORE_NAME":
                self.globals[arg] = stack.pop()
            elif op == "FORMAT_VALUE":
                stack.append(_fmt(stack.pop()))
            elif op == "BUILD_STRING":
                parts = [stack.pop() for _ in range(arg)][::-1]
                stack.append("".join(_fmt(p) for p in parts))
            elif op == "BUILD_LIST":
                items = [stack.pop() for _ in range(arg)][::-1]
                stack.append(items)
            elif op == "BUILD_DICT":
                d = {}
                pairs = []
                for _ in range(arg):
                    v = stack.pop()
                    k = stack.pop()
                    pairs.append((k, v))
                for k, v in reversed(pairs):
                    d[k] = v
                stack.append(d)
            elif op == "UNARY_OP":
                val = stack.pop()
                if arg == "-":
                    stack.append(-val)
                elif arg == "+":
                    stack.append(+val)
                elif arg == "not":
                    stack.append(not bool(val))
            elif op == "BINARY_OP":
                right = stack.pop()
                left = stack.pop()
                stack.append(self._binop(left, arg, right, line))
            elif op == "BINARY_SUBSCR":
                idx = stack.pop()
                tgt = stack.pop()
                stack.append(tgt[idx])
            elif op == "STORE_SUBSCR":
                val = stack.pop()
                idx = stack.pop()
                tgt = stack.pop()
                tgt[idx] = val
            elif op == "LOAD_ATTR":
                tgt = stack.pop()
                stack.append(getattr(tgt, arg))
            elif op == "CALL_FUNCTION":
                args = [stack.pop() for _ in range(arg)][::-1]
                callee = stack.pop()
                stack.append(callee(*args))
            elif op == "GET_ITER":
                iters.append(iter(stack.pop()))
            elif op == "FOR_ITER":
                try:
                    stack.append(next(iters[-1]))
                except StopIteration:
                    iters.pop()
                    ip = arg
            elif op == "JUMP":
                ip = arg
            elif op == "JUMP_IF_FALSE":
                if not bool(stack.pop()):
                    ip = arg
            elif op == "IMPORT_NAME":
                if arg not in _VM_MODULES:
                    raise InfiniteRuntimeError(f"VM module '{arg}' not found", line, 1)
                stack.append(_VM_MODULES[arg])
            elif op == "RETURN_VALUE":
                return stack.pop() if stack else None
            else:
                raise InfiniteRuntimeError(f"VM opcode '{op}' not yet implemented", line, 1)
        return None

    def _binop(self, left: Any, op: str, right: Any, line: int) -> Any:
        try:
            if op == "+":
                if isinstance(left, str) and not isinstance(right, str):
                    return left + _fmt(right)
                if isinstance(right, str) and not isinstance(left, str):
                    return _fmt(left) + right
                return left + right
            if op == "-": return left - right
            if op == "*": return left * right
            if op == "/": return left / right
            if op == "//": return left // right
            if op == "%": return left % right
            if op == "**": return left ** right
            if op == "==": return left == right
            if op == "!=": return left != right
            if op == "<": return left < right
            if op == ">": return left > right
            if op == "<=": return left <= right
            if op == ">=": return left >= right
            if op == "and": return left and right
            if op == "or": return left or right
            if op == "in": return left in right
            if op == "not in": return left not in right
        except Exception as exc:
            raise InfiniteRuntimeError(str(exc), line, 1)
        raise InfiniteRuntimeError(f"Unsupported binary op '{op}'", line, 1)
