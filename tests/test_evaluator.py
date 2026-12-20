"""Tests for core/evaluator.py. Run: python -m unittest discover tests

Most tests run the REAL pipeline: Lexer -> Parser -> Evaluator.
The random test compares against exact Fraction arithmetic (no eval anywhere)."""
import math
import random
import time
import unittest
from fractions import Fraction

from core.evaluator import Evaluator, format_number
from core.lexer import Lexer
from core.parser import Parser
from core.symbol_table import SymbolTable


def run(src):
    """Run a whole program. Returns (output_lines, runtime_errors, symbol_table)."""
    tokens, lex_errors = Lexer(src).scan()
    parser = Parser(tokens)
    program = parser.parse_program()
    assert not lex_errors and not parser.errors, (lex_errors, parser.errors)
    table = SymbolTable()
    output, errors = Evaluator(table).run(program)
    return output, errors, table


def output_of(src):
    output, errors, _ = run(src)
    assert not errors, errors
    return output


def value_of(expr):
    """Evaluate a single expression and return the number."""
    return Evaluator(SymbolTable()).evaluate(
        Parser(Lexer(f"x = {expr};").scan()[0]).parse_program().statements[0].expr)


class TestAssignmentExamples(unittest.TestCase):
    """The three examples from the assignment sheet, plus the Phase 5 example."""

    def test_example_1(self):
        self.assertEqual(output_of("x = 10; y = 5; z = x + y * 2; print(z);"), ["20"])

    def test_example_2(self):
        self.assertEqual(output_of("a = (10 + 5) * 2; print(a);"), ["30"])

    def test_example_3_power_is_right_associative(self):
        self.assertEqual(output_of("x = 2 ^ 3 ^ 2; print(x);"), ["512"])

    def test_example_4(self):
        self.assertEqual(output_of("a = 10; b = 20; c = a + b * 2; print(c);"), ["50"])


class TestArithmetic(unittest.TestCase):
    def test_each_operator(self):
        self.assertEqual(value_of("7 + 3"), 10)
        self.assertEqual(value_of("7 - 3"), 4)
        self.assertEqual(value_of("7 * 3"), 21)
        self.assertEqual(value_of("7 / 2"), 3.5)
        self.assertEqual(value_of("7 ^ 2"), 49)

    def test_precedence(self):
        self.assertEqual(value_of("2 + 3 * 4"), 14)
        self.assertEqual(value_of("(2 + 3) * 4"), 20)
        self.assertEqual(value_of("2 * 3 ^ 2"), 18)
        self.assertEqual(value_of("10 - 2 * 3"), 4)

    def test_left_associativity(self):
        self.assertEqual(value_of("10 - 3 - 2"), 5)       # not 9
        self.assertEqual(value_of("8 / 4 / 2"), 1)        # not 4
        self.assertEqual(value_of("2 - 3 + 4"), 3)

    def test_right_associativity_of_power(self):
        self.assertEqual(value_of("2 ^ 3 ^ 2"), 512)      # not 64
        self.assertEqual(value_of("(2 ^ 3) ^ 2"), 64)
        self.assertEqual(value_of("2 ^ 2 ^ 3"), 256)

    def test_unary_operators(self):
        self.assertEqual(value_of("-5"), -5)
        self.assertEqual(value_of("+5"), 5)
        self.assertEqual(value_of("--5"), 5)
        self.assertEqual(value_of("3 - -2"), 5)
        self.assertEqual(value_of("-2 ^ 2"), -4)          # unary minus is below ^
        self.assertEqual(value_of("(-2) ^ 2"), 4)
        self.assertEqual(value_of("2 ^ -1"), 0.5)
        self.assertEqual(value_of("-(3 + 4)"), -7)

    def test_decimals(self):
        self.assertAlmostEqual(value_of("1.5 + 2.25"), 3.75)
        self.assertAlmostEqual(value_of("2 ^ 0.5"), math.sqrt(2))

    def test_exact_division_stays_integer(self):
        self.assertIsInstance(value_of("10 / 5"), int)
        self.assertIsInstance(value_of("10 / 4"), float)

    def test_power_edge_cases(self):
        self.assertEqual(value_of("0 ^ 0"), 1)
        self.assertEqual(value_of("5 ^ 0"), 1)
        self.assertEqual(value_of("(-2) ^ 3"), -8)
        self.assertEqual(value_of("0 ^ 5"), 0)


class TestVariablesAndStatements(unittest.TestCase):
    def test_variables_in_expressions(self):
        self.assertEqual(output_of("a = 4; b = a * a; print(b + a);"), ["20"])

    def test_reassignment(self):
        self.assertEqual(output_of("a = 1; a = a + 1; a = a * 10; print(a);"), ["20"])

    def test_multiple_prints_in_order(self):
        self.assertEqual(output_of("print(1); print(2); print(3);"), ["1", "2", "3"])

    def test_print_expression_directly(self):
        self.assertEqual(output_of("print(2 + 3 * 4);"), ["14"])

    def test_empty_program(self):
        self.assertEqual(run("")[:2], ([], []))

    def test_symbol_table_filled_after_run(self):
        _, _, table = run("x = 10;\ny = 2.5;\nx = x + 1;")
        entries = {s.name: (s.value, s.type_name, s.line) for s in table.entries()}
        self.assertEqual(entries, {"x": (11, "int", 3), "y": (2.5, "float", 2)})

    def test_names_are_case_sensitive(self):
        _, errors, _ = run("x = 1; print(X);")
        self.assertEqual(errors[0].message, "Variable 'X' is not defined.")


class TestRuntimeErrors(unittest.TestCase):
    def test_division_by_zero(self):
        output, errors, _ = run("x = 10 / 0;")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].message, "Division by zero.")
        self.assertEqual((errors[0].line, errors[0].column), (1, 8))

    def test_division_by_zero_via_variable(self):
        _, errors, _ = run("a = 0; print(5 / a);")
        self.assertEqual(errors[0].message, "Division by zero.")

    def test_division_by_zero_in_a_subexpression(self):
        _, errors, _ = run("x = 1 + 4 / (2 - 2);")
        self.assertEqual(errors[0].message, "Division by zero.")

    def test_float_division_by_zero(self):
        _, errors, _ = run("x = 1 / 0.0;")
        self.assertEqual(errors[0].message, "Division by zero.")

    def test_undefined_variable(self):
        _, errors, _ = run("print(y);")
        self.assertEqual(errors[0].message, "Variable 'y' is not defined.")
        self.assertEqual((errors[0].line, errors[0].column), (1, 7))

    def test_undefined_variable_in_its_own_definition(self):
        _, errors, table = run("x = x + 1;")
        self.assertEqual(errors[0].message, "Variable 'x' is not defined.")
        self.assertNotIn("x", table)                      # failed assignment stores nothing

    def test_error_stops_execution_but_keeps_earlier_output(self):
        output, errors, _ = run("print(1);\nprint(2);\nx = 1 / 0;\nprint(3);")
        self.assertEqual(output, ["1", "2"])
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].line, 3)

    def test_error_string_format(self):
        _, errors, _ = run("x = 10 / 0;")
        self.assertEqual(str(errors[0]), "Runtime Error: Division by zero.  Line: 1  Column: 8")

    def test_zero_to_negative_power(self):
        _, errors, _ = run("x = 0 ^ -1;")
        self.assertIn("Division by zero", errors[0].message)

    def test_negative_base_with_fractional_exponent(self):
        _, errors, _ = run("x = (-8) ^ 0.5;")
        self.assertIn("negative number to a fractional power", errors[0].message)

    def test_negative_base_with_whole_float_exponent_is_fine(self):
        self.assertEqual(output_of("print((-2) ^ 2.0);"), ["4"])


class TestHugeNumbers(unittest.TestCase):
    """These inputs would freeze or crash plain Python. They must give a normal error, fast."""

    def timed_errors(self, src):
        start = time.time()
        _, errors, _ = run(src)
        self.assertLess(time.time() - start, 2.0, "took too long")
        return errors

    def test_tower_of_powers_does_not_hang(self):
        errors = self.timed_errors("x = 9 ^ 9 ^ 9;")
        self.assertEqual(len(errors), 1)
        self.assertIn("too large", errors[0].message)

    def test_big_but_allowed_power(self):
        self.assertEqual(output_of("print(2 ^ 100);"), ["1267650600228229401496703205376"])

    def test_repeated_squaring_is_stopped(self):
        src = "x = 10;" + "x = x * x;" * 20
        errors = self.timed_errors(src)
        self.assertIn("too large", errors[0].message)

    def test_float_overflow(self):
        errors = self.timed_errors("x = 1" + "0" * 308 + ".0 * 10;")
        self.assertIn("too large", errors[0].message)

    def test_huge_float_exponent(self):
        errors = self.timed_errors("x = 2 ^ 99999.5;")
        self.assertIn("too large", errors[0].message)

    def test_huge_integer_division_overflow(self):
        # 10^1000 has 3322 bits (allowed); dividing it by 3 needs a float it cannot fit in.
        errors = self.timed_errors("x = 10 ^ 1000; y = x / 3;")
        self.assertIn("too large", errors[0].message)

    def test_huge_integer_literal_is_a_syntax_error_not_a_crash(self):
        tokens, _ = Lexer("x = " + "9" * 5000 + ";").scan()
        parser = Parser(tokens)
        parser.parse_program()
        self.assertEqual(len(parser.errors), 1)
        self.assertIn("too large", parser.errors[0].message)

    def test_large_literal_below_python_limit_is_a_runtime_error(self):
        errors = self.timed_errors("x = " + "9" * 2000 + ";")
        self.assertIn("too large", errors[0].message)

    def test_tiny_results_underflow_to_zero_quietly(self):
        self.assertEqual(output_of("print(2 ^ -2000);"), ["0"])


class TestDeepTrees(unittest.TestCase):
    def test_long_flat_chain_does_not_hit_recursion_limit(self):
        self.assertEqual(output_of("print(" + " + ".join(["1"] * 20000) + ");"), ["20000"])

    def test_long_subtraction_chain_is_left_associative(self):
        src = "print(" + " - ".join(["1"] * 5001) + ");"        # 1 - 1 - 1 ... = 1 - 5000
        self.assertEqual(output_of(src), ["-4999"])

    def test_maximum_allowed_nesting(self):
        self.assertEqual(output_of("print(" + "(" * 90 + "7" + ")" * 90 + ");"), ["7"])


class TestFormatNumber(unittest.TestCase):
    def test_ints(self):
        self.assertEqual(format_number(20), "20")
        self.assertEqual(format_number(-3), "-3")

    def test_whole_floats_drop_the_point_zero(self):
        self.assertEqual(format_number(4.0), "4")
        self.assertEqual(format_number(-0.0), "0")

    def test_float_noise_is_rounded(self):
        self.assertEqual(format_number(0.1 + 0.2), "0.3")
        self.assertEqual(format_number(1 / 3), "0.333333333333")

    def test_through_the_pipeline(self):
        self.assertEqual(output_of("print(7 / 2); print(0.1 + 0.2); print(6 / 3);"),
                         ["3.5", "0.3", "2"])

    def test_large_floats_use_exponent_form(self):
        self.assertEqual(format_number(1e20), "1e+20")


# ---------------------------------------------------------------------------
# Randomised check: build random expression trees, compute the right answer with
# exact Fractions, print the tree as CalcLang source with only the parentheses
# that precedence requires, and compare with what our interpreter says.
# ---------------------------------------------------------------------------
PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 4}   # unary sits at level 3 (not generated here)


def random_tree(rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return ("num", rng.randint(1, 9))
    op = rng.choice("+-*/^")
    if op == "^":                                   # keep exponents small literals
        return ("bin", "^", random_tree(rng, depth - 1), ("num", rng.randint(0, 3)))
    return ("bin", op, random_tree(rng, depth - 1), random_tree(rng, depth - 1))


def exact_value(tree):
    """Exact result as a Fraction, or None when the expression divides by zero."""
    if tree[0] == "num":
        return Fraction(tree[1])
    _, op, left, right = tree
    a, b = exact_value(left), exact_value(right)
    if a is None or b is None:
        return None
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return None if b == 0 else a / b
    if a == 0 and b < 0:
        return None
    return a ** int(b)


def render(tree):
    """CalcLang source with minimal parentheses (so precedence/associativity are really tested)."""
    if tree[0] == "num":
        return str(tree[1])
    _, op, left, right = tree
    p = PREC[op]
    ls, rs = render(left), render(right)
    if left[0] == "bin":
        lp = PREC[left[1]]
        # left-assoc ops: equal level on the left is fine. '^' is right-assoc: equal level needs ( ).
        if lp < p or (op == "^" and lp == p):
            ls = f"({ls})"
    if right[0] == "bin":
        rp = PREC[right[1]]
        # left-assoc ops: equal level on the right needs ( ). '^' is right-assoc: it does not.
        if rp < p or (op != "^" and rp == p):
            rs = f"({rs})"
    return f"{ls} {op} {rs}"


class TestRandomExpressions(unittest.TestCase):
    def test_interpreter_matches_exact_arithmetic(self):
        rng = random.Random(2026)
        checked = 0
        for _ in range(1500):
            tree = random_tree(rng, 4)
            source = render(tree)
            expected = exact_value(tree)
            tokens, lex_errors = Lexer(f"x = {source};").scan()
            parser = Parser(tokens)
            program = parser.parse_program()
            self.assertEqual((lex_errors, parser.errors), ([], []), source)
            _, errors = Evaluator(SymbolTable()).run(program)
            if expected is None:
                self.assertEqual(len(errors), 1, f"expected a runtime error for: {source}")
                continue
            if errors:                              # only allowed if the value is truly huge
                self.assertIn("too large", errors[0].message, source)
                continue
            got = Evaluator(SymbolTable()).evaluate(program.statements[0].expr)
            self.assertTrue(math.isclose(float(expected), got, rel_tol=1e-9, abs_tol=1e-9),
                            f"{source} -> expected {float(expected)}, got {got}")
            checked += 1
        self.assertGreater(checked, 800)            # make sure the test really exercised things


if __name__ == "__main__":
    unittest.main()
