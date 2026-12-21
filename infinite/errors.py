"""Friendly, source-annotated errors for Infinite Language."""


class InfiniteError(Exception):
    """Base error class for Infinite Language."""

    kind = "Error"

    def __init__(self, message: str, line: int = 0, column: int = 0, source: str = ""):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column
        self.source = source

    def format(self, filename: str = "<stdin>") -> str:
        header = f"Infinite {self.kind}"
        if self.line > 0:
            header += f" in {filename} (line {self.line}, col {self.column})"
        lines = [f"{header}: {self.message}"]
        if self.source and self.line > 0:
            src_lines = self.source.splitlines()
            if 1 <= self.line <= len(src_lines):
                src_line = src_lines[self.line - 1]
                lines.append(f"  {self.line} | {src_line}")
                caret_pad = " " * (len(str(self.line)) + 3 + max(0, self.column - 1))
                lines.append(f"  {caret_pad}^")
        return "\n".join(lines)


class LexerError(InfiniteError):
    kind = "SyntaxError"


class ParserError(InfiniteError):
    kind = "SyntaxError"


class InfiniteRuntimeError(InfiniteError):
    kind = "RuntimeError"
