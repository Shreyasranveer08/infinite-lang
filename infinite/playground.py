"""Local browser playground server for Infinite Language (zero dependencies)."""

import json
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import List

from .compiler import disassemble_program
from .errors import InfiniteError
from .i18n import LanguageRegistry
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser
from .stdlib import STDLIB_MODULES
from .translator import translate_source
from .transpiler import transpile_program

UI_PATH = Path(__file__).parent / "playground_ui.html"
EXAMPLES_DIR = Path(__file__).parent.parent / "examples"


def _load_examples() -> List[dict]:
    items = []
    if EXAMPLES_DIR.exists():
        for p in sorted(EXAMPLES_DIR.glob("*.inf")):
            label = p.stem.replace("_", " ").title()
            items.append({"name": f"Example: {label}", "code": p.read_text(encoding="utf-8")})
    if not items:
        items.append({"name": "Hello Hinglish", "code": 'dikhao("Namaste Infinite!")\n'})
    return items


class PlaygroundHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html = UI_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if self.path == "/api/meta":
            reg = LanguageRegistry()
            langs = [{"code": c, "name": n} for c, n in reg.list_languages()]
            self._send_json(
                {
                    "languages": langs,
                    "examples": _load_examples(),
                    "packs": reg.packs,
                }
            )
            return

        self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            data = json.loads(body)
        except Exception:
            self._send_json({"ok": False, "error": "Invalid JSON body"}, 400)
            return

        if self.path == "/api/run":
            code = data.get("code", "")
            reg = LanguageRegistry()
            kw_map, aliases = reg.build_tables(None)
            outputs: List[str] = []
            tokens_repr: List[str] = []
            ast_repr = ""
            start = time.perf_counter()
            try:
                tokens = Lexer(code, kw_map).tokenize()
                tokens_repr = [repr(t) for t in tokens]
                print_names = {k for k, v in aliases.items() if v == "print"} | {"print"}
                program = Parser(tokens, code, kw_map, print_names=print_names).parse()
                ast_repr = repr(program)
                bytecode_repr = disassemble_program(program, name="playground.inf")
                js_code = transpile_program(program, "js", aliases)
                py_code = transpile_program(program, "py", aliases)
                c_code = transpile_program(program, "c", aliases)
                web_mod = STDLIB_MODULES["web"]
                web_mod._playground_mode = True
                web_mod._preview_html = None
                interp = Interpreter(
                    builtin_aliases=aliases,
                    source=code,
                    output_fn=lambda s: outputs.append(s),
                )
                try:
                    interp.execute(program)
                finally:
                    preview_html = web_mod._preview_html
                    web_mod._playground_mode = False
                    web_mod._preview_html = None
                elapsed = round((time.perf_counter() - start) * 1000, 2)
                self._send_json(
                    {
                        "ok": True,
                        "output": "".join(outputs),
                        "preview_html": preview_html,
                        "tokens": tokens_repr,
                        "ast": ast_repr,
                        "bytecode": bytecode_repr,
                        "js": js_code,
                        "py": py_code,
                        "c": c_code,
                        "elapsed_ms": elapsed,
                    }
                )
            except InfiniteError as err:
                elapsed = round((time.perf_counter() - start) * 1000, 2)
                self._send_json(
                    {
                        "ok": False,
                        "output": "".join(outputs),
                        "error": err.format("playground.inf"),
                        "tokens": tokens_repr,
                        "ast": ast_repr,
                        "elapsed_ms": elapsed,
                    }
                )
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc), "output": "".join(outputs)})
            return

        if self.path == "/api/translate":
            code = data.get("code", "")
            target = data.get("target", "en")
            try:
                translated = translate_source(code, target)
                self._send_json({"ok": True, "code": translated})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, 400)
            return

        self.send_error(404)

    def log_message(self, format, *args):
        # Keep terminal clean
        return


def serve_playground(port: int = 8765, open_browser: bool = True) -> None:
    url = f"http://127.0.0.1:{port}"
    server = HTTPServer(("127.0.0.1", port), PlaygroundHandler)
    print(f"Infinite Language Playground running at {url}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPlayground stopped.")
    finally:
        server.server_close()
