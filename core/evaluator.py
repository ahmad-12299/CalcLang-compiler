"""Evaluator: walks the AST produced by the parser and computes the results.

It does NOT use Python's eval(). Every operation is done by our own code.
Precedence and associativity were already settled by the parser (they are
encoded in the shape of the tree), so the evaluator only has to compute:
evaluate the children first, then apply the operator.

Usage:
    symbols = SymbolTable()
    output_lines, errors = Evaluator(symbols).run(program)
"""

import math

from core.errors import RuntimeError_
from core.parser import Assign, Binary, Number, Print, Program, Unary, Variable
from core.symbol_table import SymbolTable

# Numbers may not grow past this many bits (about 1200 decimal digits). This keeps
# huge results such as 9 ^ 9 ^ 9 from freezing the program, and keeps printing safe
# (Python refuses to print integers with more than 4300 digits).
MAX_BITS = 4000


def format_number(value: int | float) -> str:
    """How numbers are shown to the user (output tab and symbol table).
    ints          -> 20
    whole floats  -> 4.0 is shown as 4
    other floats  -> 12 significant digits, so 0.1 + 0.2 shows as 0.3"""
    if isinstance(value, int):
        return str(value)
    if value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.12g}"


class Evaluator:
    def __init__(self, symbols: SymbolTable):
        self.symbols = symbols
        self.output: list[str] = []

    # ---- statements ----------------------------------------------------------
    def run(self, program: Program) -> tuple[list[str], list[RuntimeError_]]:
        """Execute every statement in order. Stops at the first runtime error.
        Returns (printed lines, errors). Lines printed BEFORE an error are kept."""
        self.output = []
        try:
            for statement in program.statements:
                self._execute(statement)
        except RuntimeError_ as error:
            return self.output, [error]
        return self.output, []

    def _execute(self, statement) -> None:
        if isinstance(statement, Assign):
            value = self.evaluate(statement.expr)
            self.symbols.assign(statement.name, value, statement.line)
        elif isinstance(statement, Print):
            self.output.append(format_number(self.evaluate(statement.expr)))
        else:
            raise TypeError(f"Unknown statement: {statement!r}")

    # ---- expressions -----------------------------------------------------------
    def evaluate(self, root) -> int | float:
        """Evaluate an expression tree.

        This is a post-order traversal (children first, then the operator) written
        with an explicit stack instead of recursion. A chain like 1+1+1+...+1 makes a
        very deep tree, and plain recursion would crash on it."""
        work = [(root, False)]   # (node, children_already_done)
        values: list[int | float] = []

        while work:
            node, children_done = work.pop()

            if isinstance(node, Number):
                values.append(self._checked(node.value, node))

            elif isinstance(node, Variable):
                symbol = self.symbols.lookup(node.name, node.line, node.column)
                values.append(symbol.value)

            elif isinstance(node, Unary):
                if not children_done:
                    work.append((node, True))
                    work.append((node.operand, False))
                else:
                    operand = values.pop()
                    values.append(-operand if node.op == "-" else operand)

            elif isinstance(node, Binary):
                if not children_done:
                    work.append((node, True))
                    work.append((node.right, False))   # pushed first, so evaluated second
                    work.append((node.left, False))    # evaluated first
                else:
                    right = values.pop()
                    left = values.pop()
                    values.append(self._apply_binary(node, left, right))
            else:
                raise TypeError(f"Unknown expression node: {node!r}")

        return values.pop()

    # ---- the arithmetic itself ------------------------------------------------------
    def _apply_binary(self, node: Binary, left, right):
        op = node.op
        try:
            if op == "+":
                result = left + right
            elif op == "-":
                result = left - right
            elif op == "*":
                result = left * right
            elif op == "/":
                result = self._divide(node, left, right)
            elif op == "^":
                result = self._power(node, left, right)
            else:
                raise TypeError(f"Unknown operator: {op}")
        except OverflowError:
            raise RuntimeError_("Result is too large to calculate.", node.line, node.column) from None
        return self._checked(result, node)

    @staticmethod
    def _divide(node: Binary, left, right):
        if right == 0:
            raise RuntimeError_("Division by zero.", node.line, node.column)
        # Exact integer division stays an int (10 / 5 -> 5); otherwise use a float (10 / 4 -> 2.5).
        if isinstance(left, int) and isinstance(right, int) and left % right == 0:
            return left // right
        return left / right

    @staticmethod
    def _power(node: Binary, base, exponent):
        if base == 0 and exponent < 0:
            raise RuntimeError_("Division by zero (0 raised to a negative power).",
                                node.line, node.column)
        if base < 0 and isinstance(exponent, float) and not exponent.is_integer():
            # Python would silently return a complex number here. CalcLang has none.
            raise RuntimeError_("Cannot raise a negative number to a fractional power.",
                                node.line, node.column)
        # Guard against enormous integer results BEFORE computing them.
        if isinstance(base, int) and isinstance(exponent, int) and exponent > 0 and abs(base) > 1:
            if exponent * math.log2(abs(base)) > MAX_BITS:
                raise RuntimeError_("Result is too large to calculate.", node.line, node.column)
        return base ** exponent

    @staticmethod
    def _checked(value, node):
        """Reject numbers that are too big (or infinite) so nothing odd can propagate."""
        too_big = (isinstance(value, int) and value.bit_length() > MAX_BITS) or \
                  (isinstance(value, float) and not math.isfinite(value))
        if too_big:
            raise RuntimeError_("Number is too large.", node.line, node.column)
        return value


# --------------------------------------------------------------------------
# Command-line demo:  python -m core.evaluator examples/basic.calc
# --------------------------------------------------------------------------
if __name__ == "__main__":
    import sys
    from core.lexer import Lexer
    from core.parser import Parser

    text = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else "x = 10; y = 5; z = x + y * 2; print(z);"
    toks, lex_errors = Lexer(text).scan()
    parser = Parser(toks)
    tree = parser.parse_program()
    problems = lex_errors + parser.errors
    if problems:
        for e in problems:
            print(e)
    else:
        table = SymbolTable()
        lines, run_errors = Evaluator(table).run(tree)
        print("\n".join(lines))
        for e in run_errors:
            print(e)
        print("--- symbol table ---")
        for s in table.entries():
            print(f"{s.name:<8} {format_number(s.value):<12} {s.type_name:<6} line {s.line}")
