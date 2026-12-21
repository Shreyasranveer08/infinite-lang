"""Infinite Language — A Python-inspired, multilingual programming language."""

__version__ = "4.0.0"

from .i18n import LanguageRegistry
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser


def run_source(source: str, filename: str = "<stdin>", languages=None, interpreter=None):
    registry = LanguageRegistry()
    kw_map, builtin_aliases = registry.build_tables(languages)
    lexer = Lexer(source, kw_map)
    tokens = lexer.tokenize()
    print_names = {k for k, v in builtin_aliases.items() if v == "print"} | {"print"}
    parser = Parser(tokens, source, kw_map, print_names=print_names)
    program = parser.parse()
    if interpreter is None:
        interpreter = Interpreter(builtin_aliases=builtin_aliases, source=source)
    else:
        interpreter.source = source
    result = interpreter.execute(program)
    return result, interpreter
