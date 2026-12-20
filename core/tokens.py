"""Token definitions for CalcLang.

A *token* is the smallest meaningful unit of source code.
The scanner (lexer) turns raw text into a list of Token objects,
and the parser then consumes that list.
"""

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """Every kind of token the CalcLang scanner can produce."""
    IDENTIFIER = auto()   # x, total, _tmp1
    NUMBER = auto()       # 10, 3.14
    PLUS = auto()         # +
    MINUS = auto()        # -
    MULTIPLY = auto()     # *
    DIVIDE = auto()       # /
    POWER = auto()        # ^
    ASSIGN = auto()       # =
    LEFT_PAREN = auto()   # (
    RIGHT_PAREN = auto()  # )
    SEMICOLON = auto()    # ;
    PRINT = auto()        # the keyword  print
    EOF = auto()          # end of input marker


@dataclass(frozen=True)
class Token:
    """One token: its type, the exact text (lexeme), and where it started."""
    type: TokenType
    lexeme: str
    line: int      # 1-based
    column: int    # 1-based

    def __str__(self) -> str:
        return f"{self.type.name:<11} {self.lexeme!r:<10} line {self.line}, col {self.column}"


# Reserved words. An identifier whose text is in this table becomes a keyword token.
KEYWORDS = {
    "print": TokenType.PRINT,
}

# Single-character tokens: the scanner looks these up directly.
SINGLE_CHAR_TOKENS = {
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.MULTIPLY,
    "/": TokenType.DIVIDE,
    "^": TokenType.POWER,
    "=": TokenType.ASSIGN,
    "(": TokenType.LEFT_PAREN,
    ")": TokenType.RIGHT_PAREN,
    ";": TokenType.SEMICOLON,
}
