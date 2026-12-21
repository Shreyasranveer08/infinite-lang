"""CLI and interactive REPL for Infinite Language."""

import argparse
import sys
from pathlib import Path
from typing import Optional, Set

from . import __version__
from .compiler import BytecodeCompiler, disassemble_program
from .errors import InfiniteError
from .i18n import LanguageRegistry
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser
from .playground import serve_playground
from .translator import translate_source
from .transpiler import transpile_program
from .vm import InfiniteVM


def _parse_langs(lang_arg: Optional[str]) -> Optional[Set[str]]:
    if not lang_arg or lang_arg.strip().lower() == "all":
        return None
    return {p.strip().lower() for p in lang_arg.split(",") if p.strip()}


def run_file(
    path_str: str,
    languages: Optional[Set[str]] = None,
    show_tokens=False,
    show_ast=False,
    show_bytecode=False,
    use_vm=False,
) -> int:
    path = Path(path_str)
    if not path.exists():
        print(f"Infinite Error: File not found: {path_str}", file=sys.stderr)
        return 1
    source = path.read_text(encoding="utf-8")
    registry = LanguageRegistry()
    kw_map, builtin_aliases = registry.build_tables(languages)

    try:
        tokens = Lexer(source, kw_map).tokenize()
        if show_tokens:
            for tok in tokens:
                print(tok)
            return 0
        print_names = {k for k, v in builtin_aliases.items() if v == "print"} | {"print"}
        program = Parser(tokens, source, kw_map, print_names=print_names).parse()
        if show_ast:
            print(program)
            return 0
        if show_bytecode:
            print(disassemble_program(program, name=path.name))
            return 0
        if use_vm:
            code_obj = BytecodeCompiler(name=path.name).compile(program)
            InfiniteVM(builtin_aliases=builtin_aliases).run(code_obj)
            return 0
        interp = Interpreter(
            builtin_aliases=builtin_aliases,
            source=source,
            base_dir=path.parent,
            kw_map=kw_map,
        )
        interp.execute(program)
        return 0
    except InfiniteError as err:
        print(err.format(str(path)), file=sys.stderr)
        return 1


def run_repl(languages: Optional[Set[str]] = None) -> int:
    registry = LanguageRegistry()
    kw_map, builtin_aliases = registry.build_tables(languages)
    interp = Interpreter(builtin_aliases=builtin_aliases)

    print(f"Infinite Language v{__version__} (Python-style, Multilingual)")
    print("Type in ANY supported language (English, Hinglish, Hindi, Spanish, Japanese, ...).")
    print("Commands: :langs (list languages), :exit / :quit\n")

    buffer = []
    while True:
        try:
            prompt = "... " if buffer else "inf> "
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not buffer and line.strip() in (":exit", ":quit", "exit()", "quit()"):
            print("Bye!")
            break
        if not buffer and line.strip() == ":langs":
            for code, name in registry.list_languages():
                print(f"  {code:<10} {name}")
            continue

        buffer.append(line)
        # If line ends with ':' or is indented inside a block, wait for blank line
        if line.rstrip().endswith(":") or (len(buffer) > 1 and line != ""):
            continue

        source = "\n".join(buffer)
        buffer.clear()
        if not source.strip():
            continue

        try:
            tokens = Lexer(source, kw_map).tokenize()
            print_names = {k for k, v in builtin_aliases.items() if v == "print"} | {"print"}
            program = Parser(tokens, source, kw_map, print_names=print_names).parse()
            interp.source = source
            result = interp.execute(program)
            if result is not None:
                print(result)
        except InfiniteError as err:
            print(err.format("<repl>"))


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        prog="infinite",
        description="Infinite Language — Python-like syntax, write in ANY human language.",
    )
    parser.add_argument("file", nargs="?", help="Path to an .inf source file (omit to start REPL)")
    parser.add_argument(
        "--lang",
        default="all",
        help="Language pack(s) to enable, comma-separated (default: all)",
    )
    parser.add_argument("--langs", action="store_true", help="List all supported languages and exit")
    parser.add_argument("--tokens", action="store_true", help="Print lexer tokens and exit")
    parser.add_argument("--ast", action="store_true", help="Print parsed AST and exit")
    parser.add_argument("--bytecode", action="store_true", help="Print compiled bytecode disassembly and exit")
    parser.add_argument("--vm", action="store_true", help="Execute using the Infinite stack bytecode VM")
    parser.add_argument(
        "--translate",
        metavar="LANG",
        help="Translate an .inf file's keywords/builtins into LANG (e.g. hi, hinglish, en, es, ja)",
    )
    parser.add_argument(
        "--target",
        metavar="TARGET",
        help="Compile/transpile an .inf file to another platform: js, py, or c",
    )
    parser.add_argument(
        "--playground",
        action="store_true",
        help="Launch the interactive Infinite Web Playground in your browser",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="Port for the web playground (default: 8765)",
    )
    parser.add_argument("--version", action="version", version=f"Infinite Language v{__version__}")

    args = parser.parse_args(argv)

    if args.langs:
        registry = LanguageRegistry()
        print("Supported languages in Infinite Language:")
        for code, name in registry.list_languages():
            print(f"  {code:<10} {name}")
        return 0

    if args.playground:
        serve_playground(port=args.port, open_browser=True)
        return 0

    languages = _parse_langs(args.lang)
    if args.file:
        if args.translate:
            path = Path(args.file)
            if not path.exists():
                print(f"Infinite Error: File not found: {args.file}", file=sys.stderr)
                return 1
            src = path.read_text(encoding="utf-8")
            try:
                print(translate_source(src, args.translate, source_langs=languages))
                return 0
            except ValueError as exc:
                print(f"Infinite Error: {exc}", file=sys.stderr)
                return 1
        if args.target:
            path = Path(args.file)
            if not path.exists():
                print(f"Infinite Error: File not found: {args.file}", file=sys.stderr)
                return 1
            src = path.read_text(encoding="utf-8")
            reg = LanguageRegistry()
            kw_map, aliases = reg.build_tables(languages)
            print_names = {k for k, v in aliases.items() if v == "print"} | {"print"}
            try:
                tokens = Lexer(src, kw_map).tokenize()
                prog = Parser(tokens, src, kw_map, print_names=print_names).parse()
                print(transpile_program(prog, args.target, builtin_aliases=aliases))
                return 0
            except (InfiniteError, ValueError) as exc:
                print(f"Infinite Error: {exc}", file=sys.stderr)
                return 1
        return run_file(
            args.file,
            languages=languages,
            show_tokens=args.tokens,
            show_ast=args.ast,
            show_bytecode=args.bytecode,
            use_vm=args.vm,
        )
    return run_repl(languages=languages)


if __name__ == "__main__":
    raise SystemExit(main())
