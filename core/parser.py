"""Hand-written recursive-descent parser for CalcLang.

There is ONE parse function per grammar rule (see docs/grammar.md section 10).
The grammar is LL(1), so the parser only ever looks at the CURRENT token
(one token of lookahead) and never backtracks.

The parser builds an AST (abstract syntax tree). Precedence and associativity
are baked into the tree shape, so the evaluator never has to think about them.

Usage:
    parser = Parser(tokens)
    program = parser.parse_program()
    parser.errors      # list of SyntaxError_ (empty if the program is valid)
"""

from dataclasses import dataclass

from core.errors import SyntaxError_
from core.tokens import Token, TokenType as T


# --------------------------------------------------------------------------
# 1. AST node classes
# --------------------------------------------------------------------------
@dataclass
class Number:
    value: int | float
    line: int
    column: int


@dataclass
class Variable:
    name: str
    line: int
    column: int


@dataclass
class Unary:
    op: str            # "+" or "-"
    operand: "Expr"
    line: int
    column: int


@dataclass
class Binary:
    op: str            # "+", "-", "*", "/", "^"
    left: "Expr"
    right: "Expr"
    line: int          # position of the operator
    column: int


Expr = Number | Variable | Unary | Binary


@dataclass
class Assign:
    name: str
    expr: Expr
    line: int
    column: int


@dataclass
class Print:
    expr: Expr
    line: int
    column: int


Statement = Assign | Print


@dataclass
class Program:
    statements: list[Statement]


# --------------------------------------------------------------------------
# 2. "Expected" lists used in error messages (taken from FIRST/FOLLOW sets)
# --------------------------------------------------------------------------
MAX_NESTING = 100   # deepest allowed nesting of "(" and unary signs

EXPECT_STATEMENT = ("IDENTIFIER", "PRINT")                     # FIRST(Stmt)
EXPECT_OPERAND = ("NUMBER", "IDENTIFIER", "LEFT_PAREN")         # FIRST(Primary)


def _join_expected(names) -> str:
    """['A'] -> 'A'   ['A','B'] -> 'A or B'   ['A','B','C'] -> 'A, B or C'"""
    names = list(names)
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " or " + names[-1]


def _describe(token: Token) -> str:
    if token.type is T.EOF:
        return "end of input"
    return f"{token.type.name} '{token.lexeme}'"


# --------------------------------------------------------------------------
# 3. The parser
# --------------------------------------------------------------------------
class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0
        self.errors: list[SyntaxError_] = []
        self._depth = 0    # current nesting level of parentheses / unary signs

    # ---- token helpers -----------------------------------------------------
    def _peek(self) -> Token:
        """The current token (our one token of lookahead)."""
        return self.tokens[self.pos]

    def _previous(self) -> Token:
        return self.tokens[self.pos - 1]

    def _advance(self) -> Token:
        """Consume and return the current token. Never moves past EOF."""
        token = self.tokens[self.pos]
        if token.type is not T.EOF:
            self.pos += 1
        return token

    def _check(self, *types: T) -> bool:
        return self._peek().type in types

    def _error_here(self, expected: tuple[str, ...], prefix: str = "Unexpected") -> SyntaxError_:
        """Build an error pointing at the current token."""
        tok = self._peek()
        if tok.type is T.EOF:
            message = f"Unexpected end of input. Expected: {_join_expected(expected)}"
        else:
            message = f"{prefix} {_describe(tok)}. Expected: {_join_expected(expected)}"
        return SyntaxError_(message, tok.line, tok.column)

    # ---- grammar rules -----------------------------------------------------
    def parse_program(self) -> Program:
        """Program -> StmtList ;   StmtList -> Stmt StmtList | epsilon
        The loop below is the StmtList rule. On a syntax error we record it,
        skip to a safe point (panic mode) and keep going, so several errors
        can be reported in one run."""
        statements: list[Statement] = []
        while not self._check(T.EOF):
            try:
                statements.append(self.parse_statement())
            except SyntaxError_ as error:
                self.errors.append(error)
                self._depth = 0            # an error may have left the counter raised
                self._synchronize()
        return Program(statements)

    def parse_statement(self) -> Statement:
        """Stmt -> Assignment | PrintStmt   (decided by one token: FIRST sets)"""
        if self._check(T.IDENTIFIER):
            return self.parse_assignment()
        if self._check(T.PRINT):
            return self.parse_print()
        raise self._error_here(EXPECT_STATEMENT)

    def parse_assignment(self) -> Assign:
        """Assignment -> IDENTIFIER ASSIGN Expr SEMICOLON"""
        name_tok = self._advance()
        if not self._check(T.ASSIGN):
            raise self._error_here(("ASSIGN",))
        self._advance()
        expr = self.parse_expression()
        self._expect_semicolon()
        return Assign(name_tok.lexeme, expr, name_tok.line, name_tok.column)

    def parse_print(self) -> Print:
        """PrintStmt -> PRINT LEFT_PAREN Expr RIGHT_PAREN SEMICOLON"""
        print_tok = self._advance()
        if not self._check(T.LEFT_PAREN):
            raise self._error_here(("LEFT_PAREN",))
        self._advance()
        expr = self.parse_expression()
        self._expect_right_paren()
        self._expect_semicolon()
        return Print(expr, print_tok.line, print_tok.column)

    def parse_expression(self) -> Expr:
        """Expr -> Term Expr' ;  Expr' -> (+|-) Term Expr' | epsilon
        Written as a LOOP, which builds a LEFT-associative tree:
        10 - 3 - 2  becomes  ((10 - 3) - 2)."""
        left = self.parse_term()
        while self._check(T.PLUS, T.MINUS):
            op = self._advance()
            right = self.parse_term()
            left = Binary(op.lexeme, left, right, op.line, op.column)
        return left

    def parse_term(self) -> Expr:
        """Term -> Unary Term' ;  Term' -> (*|/) Unary Term' | epsilon  (left-assoc loop)"""
        left = self.parse_unary()
        while self._check(T.MULTIPLY, T.DIVIDE):
            op = self._advance()
            right = self.parse_unary()
            left = Binary(op.lexeme, left, right, op.line, op.column)
        return left

    def parse_unary(self) -> Expr:
        """Unary -> (+|-) Unary | Power   (recursion handles --5)"""
        self._enter_nesting()
        try:
            if self._check(T.PLUS, T.MINUS):
                op = self._advance()
                operand = self.parse_unary()
                return Unary(op.lexeme, operand, op.line, op.column)
            return self.parse_power()
        finally:
            self._depth -= 1

    def parse_power(self) -> Expr:
        """Power -> Primary Power' ;  Power' -> ^ Unary | epsilon
        The right side calls parse_unary (which leads back to parse_power), so
        the recursion goes to the RIGHT: 2 ^ 3 ^ 2  becomes  2 ^ (3 ^ 2)."""
        base = self.parse_primary()
        if self._check(T.POWER):
            op = self._advance()
            exponent = self.parse_unary()
            return Binary(op.lexeme, base, exponent, op.line, op.column)
        return base

    def parse_primary(self) -> Expr:
        """Primary -> NUMBER | IDENTIFIER | LEFT_PAREN Expr RIGHT_PAREN"""
        tok = self._peek()
        if tok.type is T.NUMBER:
            self._advance()
            try:
                value = float(tok.lexeme) if "." in tok.lexeme else int(tok.lexeme)
            except ValueError:   # Python refuses integers with more than 4300 digits
                raise SyntaxError_("Number literal is too large", tok.line, tok.column) from None
            return Number(value, tok.line, tok.column)
        if tok.type is T.IDENTIFIER:
            self._advance()
            return Variable(tok.lexeme, tok.line, tok.column)
        if tok.type is T.LEFT_PAREN:
            self._advance()
            # No depth counter needed here: parse_expression always goes through
            # parse_unary, which counts every nesting level.
            inner = self.parse_expression()
            self._expect_right_paren()
            return inner
        raise self._error_here(EXPECT_OPERAND)

    def _enter_nesting(self) -> None:
        """Python has a recursion limit, so absurdly deep nesting such as 1000
        opening parentheses would crash the program. We stop at MAX_NESTING and
        report a normal syntax error instead."""
        self._depth += 1
        if self._depth > MAX_NESTING:
            tok = self._peek()
            raise SyntaxError_(
                f"Expression is nested too deeply (limit is {MAX_NESTING} levels)",
                tok.line, tok.column)

    # ---- specific "expect" helpers with friendly messages -----------------
    def _expect_right_paren(self) -> None:
        if self._check(T.RIGHT_PAREN):
            self._advance()
            return
        tok = self._peek()
        found = "end of input" if tok.type is T.EOF else _describe(tok)
        raise SyntaxError_(
            f"Missing closing parenthesis. Expected: RIGHT_PAREN, found {found}",
            tok.line, tok.column)

    def _expect_semicolon(self) -> None:
        """A missing ';' is reported at the END OF THE PREVIOUS TOKEN (that is where
        the user forgot it, which may be on an earlier line than the next token).
        If the next token starts a new statement, we pretend the ';' was there and
        keep parsing, so the next statement is still checked."""
        if self._check(T.SEMICOLON):
            self._advance()
            return
        prev = self._previous()
        tok = self._peek()
        found = "end of input" if tok.type is T.EOF else _describe(tok)
        error = SyntaxError_(
            f"Missing semicolon. Expected: SEMICOLON, found {found}",
            prev.line, prev.column + len(prev.lexeme))
        if self._check(T.IDENTIFIER, T.PRINT, T.EOF):
            self.errors.append(error)      # record it and carry on
        else:
            raise error                    # e.g. "x = 1 )" -> skip to next ';'

    # ---- error recovery ----------------------------------------------------
    def _synchronize(self) -> None:
        """Panic mode: skip tokens until just after the next ';' (or EOF).
        This always consumes at least one token unless we are already at EOF,
        so the parse loop can never get stuck."""
        while not self._check(T.SEMICOLON, T.EOF):
            self._advance()
        if self._check(T.SEMICOLON):
            self._advance()


# --------------------------------------------------------------------------
# 4. Parse-tree printer (for the GUI "Parsing" tab and for debugging)
# --------------------------------------------------------------------------
_OP_NAMES = {"+": "Add", "-": "Subtract", "*": "Multiply", "/": "Divide", "^": "Power"}


def _label_and_children(node) -> tuple[str, list]:
    if isinstance(node, Program):
        return "Program", node.statements
    if isinstance(node, Assign):
        return f"Assign {node.name}", [node.expr]
    if isinstance(node, Print):
        return "Print", [node.expr]
    if isinstance(node, Binary):
        return f"{_OP_NAMES[node.op]} ({node.op})", [node.left, node.right]
    if isinstance(node, Unary):
        return f"Unary ({node.op})", [node.operand]
    if isinstance(node, Number):
        return f"Number {node.value}", []
    if isinstance(node, Variable):
        return f"Variable {node.name}", []
    raise TypeError(f"Unknown AST node: {node!r}")


# Deeper levels are not printed. The indentation of a level grows with its depth, so the
# text of a very long chain such as 1+1+1+...+1 would otherwise grow with the SQUARE of
# its length (20,000 terms would need over a gigabyte). Real programs are far shallower.
MAX_TREE_DEPTH = 40
DEPTH_CUT_TEXT = "... (deeper levels not shown)"


def format_tree(node) -> str:
    """Return the tree as indented text using box-drawing characters.
    Uses an explicit stack instead of recursion, so a very long chain such as
    1+1+1+...+1 (a deep left-leaning tree) cannot hit Python's recursion limit.
    Levels deeper than MAX_TREE_DEPTH are replaced by one "not shown" line."""
    lines: list[str] = []
    # Each stack item: (node, prefix, is_last_child, is_root, depth)
    stack = [(node, "", True, True, 0)]
    while stack:
        n, prefix, is_last, is_root, depth = stack.pop()
        label, children = _label_and_children(n)
        if is_root:
            lines.append(label)
            child_prefix = ""
        else:
            lines.append(prefix + ("└── " if is_last else "├── ") + label)
            child_prefix = prefix + ("    " if is_last else "│   ")
        if children and depth >= MAX_TREE_DEPTH:
            lines.append(child_prefix + "└── " + DEPTH_CUT_TEXT)
            continue
        # Push children in reverse so the first child is printed first.
        for i in range(len(children) - 1, -1, -1):
            stack.append((children[i], child_prefix, i == len(children) - 1, False, depth + 1))
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Command-line demo:  python -m core.parser examples/basic.calc
# --------------------------------------------------------------------------
if __name__ == "__main__":
    import sys
    from core.lexer import Lexer

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # box-drawing chars on Windows consoles
    text = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else "x = 2 + 3 * 4;"
    toks, lex_errors = Lexer(text).scan()
    for e in lex_errors:
        print(e)
    p = Parser(toks)
    tree = p.parse_program()
    print(format_tree(tree))
    for e in p.errors:
        print(e)
