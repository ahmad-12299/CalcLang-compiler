"""Error types shared by every compiler phase.

Each phase raises its own error class, so the GUI can show
lexical, syntax and runtime errors separately and never crash.
"""


class CalcLangError(Exception):
    """Base class. Carries a message and (when known) a line and column."""

    kind = "Error"

    def __init__(self, message: str, line: int | None = None, column: int | None = None):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self) -> str:
        where = ""
        if self.line is not None:
            where = f"  Line: {self.line}"
            if self.column is not None:
                where += f"  Column: {self.column}"
        return f"{self.kind}: {self.message}{where}"


class LexicalError(CalcLangError):
    """Bad character or malformed number found by the scanner."""
    kind = "Lexical Error"


class SyntaxError_(CalcLangError):
    """Grammar violation found by the parser (named with _ to avoid Python's SyntaxError)."""
    kind = "Syntax Error"


class RuntimeError_(CalcLangError):
    """Problem while evaluating: division by zero, undefined variable, ..."""
    kind = "Runtime Error"
