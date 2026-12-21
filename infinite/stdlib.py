"""Universal Standard Library for Infinite Language v3.0.

Provides zero-dependency built-in modules spanning:
- Data Science & Math (`stats`)
- Databases / SQL (`db` via SQLite3)
- Scripting & File Automation (`fs`, `sysinfo`)
- Web Development (`web`)
- Security / Hashing / Blockchain basics (`crypto`)
"""

import hashlib
import hmac
import math
import os
import platform
import sqlite3
import statistics
import sys
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional


class _SQLiteDB:
    """Simple, friendly SQLite database wrapper for Infinite."""

    def __init__(self, path: str = ":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row

    def exec(self, sql: str, params: Optional[List[Any]] = None) -> int:
        cur = self.conn.execute(sql, params or [])
        self.conn.commit()
        return cur.rowcount

    def query(self, sql: str, params: Optional[List[Any]] = None) -> List[Dict[str, Any]]:
        cur = self.conn.execute(sql, params or [])
        return [dict(row) for row in cur.fetchall()]

    def close(self) -> None:
        self.conn.close()


class _DBModule:
    def open(self, path: str = ":memory:") -> _SQLiteDB:
        return _SQLiteDB(path)


class _FSModule:
    def read(self, path: str, encoding: str = "utf-8") -> str:
        return Path(path).read_text(encoding=encoding)

    def write(self, path: str, content: str, encoding: str = "utf-8") -> int:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p.write_text(str(content), encoding=encoding)

    def append(self, path: str, content: str, encoding: str = "utf-8") -> int:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding=encoding) as f:
            return f.write(str(content))

    def exists(self, path: str) -> bool:
        return Path(path).exists()

    def listdir(self, path: str = ".") -> List[str]:
        return sorted(p.name for p in Path(path).iterdir())

    def mkdir(self, path: str) -> None:
        Path(path).mkdir(parents=True, exist_ok=True)

    def remove(self, path: str) -> bool:
        p = Path(path)
        if p.exists() and p.is_file():
            p.unlink()
            return True
        return False


class _StatsModule:
    def mean(self, xs: List[float]) -> float:
        return statistics.mean(xs)

    def median(self, xs: List[float]) -> float:
        return statistics.median(xs)

    def mode(self, xs: List[Any]) -> Any:
        return statistics.mode(xs)

    def stdev(self, xs: List[float]) -> float:
        return statistics.stdev(xs) if len(xs) > 1 else 0.0

    def variance(self, xs: List[float]) -> float:
        return statistics.variance(xs) if len(xs) > 1 else 0.0

    def dot(self, a: List[float], b: List[float]) -> float:
        if len(a) != len(b):
            raise ValueError("dot() vectors must have the same length")
        return sum(x * y for x, y in zip(a, b))

    def linspace(self, start: float, stop: float, num: int = 10) -> List[float]:
        if num <= 1:
            return [float(start)]
        step = (stop - start) / (num - 1)
        return [start + step * i for i in range(num)]

    def corr(self, a: List[float], b: List[float]) -> float:
        if len(a) != len(b) or len(a) < 2:
            raise ValueError("corr() requires two equal-length lists of size >= 2")
        ma, mb = statistics.mean(a), statistics.mean(b)
        num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
        return 0.0 if den == 0 else num / den


class _CryptoModule:
    def sha256(self, text: str) -> str:
        return hashlib.sha256(str(text).encode("utf-8")).hexdigest()

    def sha512(self, text: str) -> str:
        return hashlib.sha512(str(text).encode("utf-8")).hexdigest()

    def md5(self, text: str) -> str:
        return hashlib.md5(str(text).encode("utf-8")).hexdigest()

    def hmac_sha256(self, key: str, text: str) -> str:
        return hmac.new(str(key).encode("utf-8"), str(text).encode("utf-8"), hashlib.sha256).hexdigest()

    def uuid(self) -> str:
        return str(uuid.uuid4())


class _WebModule:
    # Populated during playground runs so websites & games render live in the Preview tab
    _preview_html: Optional[str] = None
    _playground_mode: bool = False

    def html(self, title: str, body: str) -> str:
        out = (
            "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"UTF-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{title}</title></head><body>{body}</body></html>"
        )
        return out

    def site(self, title: str, body: str, css: str = "", js: str = "") -> str:
        """Build a complete HTML + CSS + JS website page and stage it for live preview."""
        out = (
            "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"UTF-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{title}</title>"
            f"<style>{css}</style></head>"
            f"<body>{body}<script>{js}</script></body></html>"
        )
        if self._playground_mode:
            self._preview_html = out
        return out

    def preview(self, html: str) -> str:
        """Send an HTML website or game straight to Infinite Code's live Preview tab."""
        self._preview_html = str(html)
        return str(html)

    def serve(self, port: int, routes: Dict[str, Any]) -> None:
        if self._playground_mode:
            # In the browser playground, never block the HTTP worker thread;
            # instead preview the "/" route immediately inside the Preview tab!
            root_val = routes.get("/") or (next(iter(routes.values())) if routes else "")
            body = root_val() if callable(root_val) else root_val
            self._preview_html = str(body)
            print(f"[Live Preview ready for localhost:{port} — switch to Preview tab!]")
            print(f"Routes registered: {', '.join(routes.keys())}")
            return

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.split("?", 1)[0]
                if path not in routes:
                    self.send_response(404)
                    self.end_headers()
                    self.wfile.write(b"404 Not Found")
                    return
                val = routes[path]
                body = val() if callable(val) else val
                text = str(body)
                ctype = "text/html; charset=utf-8" if "<html" in text.lower() or "<h1" in text.lower() else "text/plain; charset=utf-8"
                raw = text.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, format, *args):
                return

        server = HTTPServer(("127.0.0.1", int(port)), Handler)
        print(f"Infinite Web Server running at http://127.0.0.1:{port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


class _GameModule:
    def canvas(self, title: str, width: int = 420, height: int = 320, js: str = "", info: str = "") -> str:
        """Create a playable HTML5 canvas game page right from Infinite Language."""
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
  body{{margin:0;background:#111318;color:#e5e7eb;font-family:-apple-system,Segoe UI,sans-serif;display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:100vh;padding:10px;box-sizing:border-box;}}
  h2{{margin:0 0 8px;font-size:16px;font-weight:600;color:#f3f4f6;}}
  canvas{{background:#181b22;border:1px solid #2e3440;border-radius:8px;display:block;}}
  .info{{margin-top:8px;font-size:12px;color:#9ca3af;}}
</style>
</head>
<body>
  <h2>{title}</h2>
  <canvas id="game" width="{width}" height="{height}" tabindex="0"></canvas>
  <div class="info" id="info">{info}</div>
  <script>{js}</script>
</body>
</html>"""
        STDLIB_MODULES["web"]._preview_html = html
        return html


class _SysInfoModule:
    def platform(self) -> str:
        return platform.platform()

    def cwd(self) -> str:
        return os.getcwd()

    def env(self, name: str, default: str = "") -> str:
        return os.environ.get(name, default)

    def python_version(self) -> str:
        return sys.version.split()[0]


STDLIB_MODULES: Dict[str, Any] = {
    "db": _DBModule(),
    "fs": _FSModule(),
    "stats": _StatsModule(),
    "crypto": _CryptoModule(),
    "web": _WebModule(),
    "game": _GameModule(),
    "sysinfo": _SysInfoModule(),
}
