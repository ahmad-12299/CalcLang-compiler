"""Hand-written DFA scanner (lexer) for CalcLang.

The scanner reads the source ONE CHARACTER AT A TIME and moves between
states using a transition table (see docs/dfa_design.md). It does not use
eval() or regular expressions.

Usage:
    tokens, errors = Lexer(source_text).scan()
"""

from enum import Enum, auto

from core.errors import LexicalError
from core.tokens import KEYWORDS, SINGLE_CHAR_TOKENS, Token, TokenType


# --------------------------------------------------------------------------
# 1. DFA states
# --------------------------------------------------------------------------
class State(Enum):
    START = auto()          # S0: between tokens
    IN_IDENTIFIER = auto()  # S1: letter/_ then letters, digits, _
    IN_INTEGER = auto()     # S2: digits
    AFTER_DOT = auto()      # S3: digits '.'  (needs a digit next)
    IN_FRACTION = auto()    # S4: digits '.' digits
    OPERATOR = auto()       # S5: one of + - * / ^ = ( ) ;
    ERROR = auto()          # dead state


# States in which the scanner may stop and emit a token.
ACCEPTING_STATES = {
    State.IN_IDENTIFIER,
    State.IN_INTEGER,
    State.IN_FRACTION,
    State.OPERATOR,
}


# --------------------------------------------------------------------------
# 2. Character classes (the "alphabet" of the DFA)
# --------------------------------------------------------------------------
class CharClass(Enum):
    LETTER = auto()      # A-Z a-z _
    DIGIT = auto()       # 0-9
    DOT = auto()         # .
    OPERATOR = auto()    # + - * / ^ = ( ) ;
    WHITESPACE = auto()  # space, tab, \r, \n
    OTHER = auto()       # anything else (invalid in CalcLang)
    EOF = auto()         # end of input


_LETTERS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_")
_DIGITS = set("0123456789")
_WHITESPACE = set(" \t\r\n")


def classify(ch: str | None) -> CharClass:
    """Map a single character (or None at end of input) to its class."""
    if ch is None:
        return CharClass.EOF
    if ch in _LETTERS:
        return CharClass.LETTER
    if ch in _DIGITS:
        return CharClass.DIGIT
    if ch == ".":
        return CharClass.DOT
    if ch in SINGLE_CHAR_TOKENS:
        return CharClass.OPERATOR
    if ch in _WHITESPACE:
        return CharClass.WHITESPACE
    return CharClass.OTHER


# --------------------------------------------------------------------------
# 3. Transition table:  (state, character class) -> next state
#    A pair that is NOT listed means "no transition".
#    From an accepting state that means: emit the token, do not consume the char.
# --------------------------------------------------------------------------
C = CharClass
S = State

TRANSITIONS: dict[tuple[State, CharClass], State] = {
    # S0 START
    (S.START, C.LETTER): S.IN_IDENTIFIER,
    (S.START, C.DIGIT): S.IN_INTEGER,
    (S.START, C.OPERATOR): S.OPERATOR,
    (S.START, C.DOT): S.ERROR,       # ".5" -> invalid character '.'
    (S.START, C.OTHER): S.ERROR,     # '@', '#', '$', ...
    # S1 IN_IDENTIFIER
    (S.IN_IDENTIFIER, C.LETTER): S.IN_IDENTIFIER,
    (S.IN_IDENTIFIER, C.DIGIT): S.IN_IDENTIFIER,
    # S2 IN_INTEGER
    (S.IN_INTEGER, C.DIGIT): S.IN_INTEGER,
    (S.IN_INTEGER, C.DOT): S.AFTER_DOT,
    (S.IN_INTEGER, C.LETTER): S.ERROR,       # "12abc"
    # S3 AFTER_DOT: only a digit may follow; everything else is malformed
    (S.AFTER_DOT, C.DIGIT): S.IN_FRACTION,
    (S.AFTER_DOT, C.LETTER): S.ERROR,
    (S.AFTER_DOT, C.DOT): S.ERROR,
    (S.AFTER_DOT, C.OPERATOR): S.ERROR,
    (S.AFTER_DOT, C.WHITESPACE): S.ERROR,
    (S.AFTER_DOT, C.OTHER): S.ERROR,
    (S.AFTER_DOT, C.EOF): S.ERROR,           # "3." at end of file
    # S4 IN_FRACTION
    (S.IN_FRACTION, C.DIGIT): S.IN_FRACTION,
    (S.IN_FRACTION, C.DOT): S.ERROR,         # "1.2.3"
    (S.IN_FRACTION, C.LETTER): S.ERROR,      # "1.5x"
}

# After a malformed number, the scanner swallows the rest of the "word"
# (letters, digits, dots) so that one bad literal gives ONE error message.
_BAD_LEXEME_CLASSES = {C.LETTER, C.DIGIT, C.DOT}


# --------------------------------------------------------------------------
# 4. The scanner
# --------------------------------------------------------------------------
class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0       # index of the next unread character
        self.line = 1      # 1-based
        self.column = 1    # 1-based
        self.tokens: list[Token] = []
        self.errors: list[LexicalError] = []

    # ---- character helpers -------------------------------------------------
    def _peek(self) -> str | None:
        """Look at the next character without consuming it (None at end)."""
        return self.source[self.pos] if self.pos < len(self.source) else None

    def _advance(self) -> str:
        """Consume one character and update line/column."""
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    # ---- main entry point --------------------------------------------------
    def scan(self) -> tuple[list[Token], list[LexicalError]]:
        """Scan the whole source. Always ends the token list with EOF.
        Lexical errors are collected (not raised) so several can be shown at once."""
        self.pos, self.line, self.column = 0, 1, 1
        self.tokens, self.errors = [], []

        while True:
            self._skip_whitespace()
            if self._peek() is None:
                self.tokens.append(Token(TokenType.EOF, "", self.line, self.column))
                return self.tokens, self.errors
            self._scan_one_token()

    def _skip_whitespace(self) -> None:
        while classify(self._peek()) is CharClass.WHITESPACE:
            self._advance()

    # ---- run the DFA for one token ----------------------------------------
    def _scan_one_token(self) -> None:
        start_line, start_col = self.line, self.column
        state = State.START
        lexeme = ""

        # Follow transitions while the table has one for (state, next char).
        while True:
            cls = classify(self._peek())
            next_state = TRANSITIONS.get((state, cls))
            if next_state is None:
                break                      # no transition: stop here
            # Entering ERROR from the middle of a number: only swallow the char if it
            # belongs to the bad "word" (letter/digit/dot). A following ';', ')', space
            # or end-of-file must stay unread so scanning can continue normally.
            if (next_state is State.ERROR and state is not State.START
                    and cls not in _BAD_LEXEME_CLASSES):
                state = State.ERROR
                break
            lexeme += self._advance()
            state = next_state
            if state in (State.OPERATOR, State.ERROR):
                break                      # S5 has no outgoing edges; ERROR is dead

        if state is State.OPERATOR:
            self._emit(SINGLE_CHAR_TOKENS[lexeme], lexeme, start_line, start_col)
        elif state is State.ERROR:
            self._report_error(lexeme, start_line, start_col)
        elif state in ACCEPTING_STATES:    # identifier / number: the char that
            self._emit_word_or_number(state, lexeme, start_line, start_col)  # stopped us is NOT consumed
        # (START can't be reached here: whitespace and EOF were handled earlier)

    # ---- helpers that build tokens / errors --------------------------------
    def _emit(self, ttype: TokenType, lexeme: str, line: int, col: int) -> None:
        self.tokens.append(Token(ttype, lexeme, line, col))

    def _emit_word_or_number(self, state: State, lexeme: str, line: int, col: int) -> None:
        if state is State.IN_IDENTIFIER:
            # Keyword check happens AFTER the DFA accepts the identifier.
            self._emit(KEYWORDS.get(lexeme, TokenType.IDENTIFIER), lexeme, line, col)
        else:
            self._emit(TokenType.NUMBER, lexeme, line, col)

    def _report_error(self, lexeme: str, line: int, col: int) -> None:
        # A lone bad character at the start of a token -> invalid character.
        if len(lexeme) == 1 and not lexeme.isdigit():
            self.errors.append(LexicalError(f"Invalid character: {lexeme}", line, col))
            return
        # Otherwise a number went wrong. Swallow the rest of the bad word.
        while classify(self._peek()) in _BAD_LEXEME_CLASSES:
            lexeme += self._advance()
        self.errors.append(LexicalError(f"Malformed numeric literal: {lexeme}", line, col))


# --------------------------------------------------------------------------
# Command-line demo:  python -m core.lexer examples/basic.calc
# --------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    text = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else "x = 10; print(x);"
    toks, errs = Lexer(text).scan()
    for t in toks:
        print(t)
    for e in errs:
        print(e)
