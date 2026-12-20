"""Tests for the recursive-descent parser. Run: python -m unittest discover tests"""
import random
import unittest

from core.grammar import compute_first
from core.lexer import Lexer
from core.parser import (Assign, Binary, Number, Parser, Print, Program, Unary,
                         Variable, EXPECT_OPERAND, EXPECT_STATEMENT, format_tree)
from core.tokens import Token, TokenType


def parse(src):
    """Scan + parse. Returns (program, lexical_errors, syntax_errors)."""
    tokens, lex_errors = Lexer(src).scan()
    parser = Parser(tokens)
    program = parser.parse_program()
    return program, lex_errors, parser.errors


def sexpr(node):
    """Compact prefix form of an expression, e.g. 2+3*4 -> '(+ 2 (* 3 4))'."""
    if isinstance(node, Number):
        return str(node.value)
    if isinstance(node, Variable):
        return node.name
    if isinstance(node, Unary):
        return f"(u{node.op} {sexpr(node.operand)})"
    if isinstance(node, Binary):
        return f"({node.op} {sexpr(node.left)} {sexpr(node.right)})"
    raise AssertionError(node)


def expr_of(src):
    """Parse 'x = <src>;' and return the expression's s-expression."""
    program, lex, syn = parse(f"x = {src};")
    assert not lex and not syn, (lex, syn)
    return sexpr(program.statements[0].expr)


class TestPrecedenceAndAssociativity(unittest.TestCase):
    def test_multiplication_binds_tighter_than_addition(self):
        self.assertEqual(expr_of("2 + 3 * 4"), "(+ 2 (* 3 4))")
        self.assertEqual(expr_of("2 * 3 + 4"), "(+ (* 2 3) 4)")

    def test_subtraction_is_left_associative(self):
        self.assertEqual(expr_of("10 - 3 - 2"), "(- (- 10 3) 2)")

    def test_division_is_left_associative(self):
        self.assertEqual(expr_of("8 / 4 / 2"), "(/ (/ 8 4) 2)")

    def test_mixed_additive_chain_is_left_associative(self):
        self.assertEqual(expr_of("1 - 2 + 3"), "(+ (- 1 2) 3)")

    def test_power_is_right_associative(self):
        self.assertEqual(expr_of("2 ^ 3 ^ 2"), "(^ 2 (^ 3 2))")

    def test_power_binds_tighter_than_multiplication(self):
        self.assertEqual(expr_of("2 * 3 ^ 2"), "(* 2 (^ 3 2))")
        self.assertEqual(expr_of("2 ^ 3 * 2"), "(* (^ 2 3) 2)")

    def test_parentheses_override_precedence(self):
        self.assertEqual(expr_of("(2 + 3) * 4"), "(* (+ 2 3) 4)")
        self.assertEqual(expr_of("(2 ^ 3) ^ 2"), "(^ (^ 2 3) 2)")

    def test_nested_parentheses(self):
        self.assertEqual(expr_of("((1))"), "1")
        self.assertEqual(expr_of("(1 + (2 * (3 - 4)))"), "(+ 1 (* 2 (- 3 4)))")


class TestUnary(unittest.TestCase):
    def test_unary_minus(self):
        self.assertEqual(expr_of("-5"), "(u- 5)")

    def test_unary_minus_is_lower_than_power(self):
        self.assertEqual(expr_of("-2 ^ 2"), "(u- (^ 2 2))")     # -4, like in maths

    def test_power_with_negative_exponent(self):
        self.assertEqual(expr_of("2 ^ -1"), "(^ 2 (u- 1))")

    def test_double_unary(self):
        self.assertEqual(expr_of("--5"), "(u- (u- 5))")
        self.assertEqual(expr_of("+-5"), "(u+ (u- 5))")

    def test_binary_then_unary(self):
        self.assertEqual(expr_of("3 - -2"), "(- 3 (u- 2))")
        self.assertEqual(expr_of("3 * -2"), "(* 3 (u- 2))")


class TestStatements(unittest.TestCase):
    def test_empty_program_is_valid(self):
        program, lex, syn = parse("")
        self.assertEqual((program.statements, lex, syn), ([], [], []))

    def test_assignment_node(self):
        program, _, syn = parse("x = 10;")
        self.assertEqual(syn, [])
        stmt = program.statements[0]
        self.assertIsInstance(stmt, Assign)
        self.assertEqual((stmt.name, sexpr(stmt.expr), stmt.line, stmt.column), ("x", "10", 1, 1))

    def test_print_node(self):
        program, _, syn = parse("print(1 + 2);")
        self.assertEqual(syn, [])
        self.assertIsInstance(program.statements[0], Print)
        self.assertEqual(sexpr(program.statements[0].expr), "(+ 1 2)")

    def test_multiple_statements_keep_order(self):
        program, _, syn = parse("x = 10; y = 5; z = x + y * 2; print(z);")
        self.assertEqual(syn, [])
        kinds = [type(s).__name__ for s in program.statements]
        self.assertEqual(kinds, ["Assign", "Assign", "Assign", "Print"])
        self.assertEqual(sexpr(program.statements[2].expr), "(+ x (* y 2))")

    def test_statements_across_lines(self):
        program, _, syn = parse("a = 1;\n\nb = 2;\n")
        self.assertEqual((len(program.statements), syn), (2, []))

    def test_number_values_are_int_or_float(self):
        program, _, _ = parse("a = 3; b = 3.5;")
        self.assertIsInstance(program.statements[0].expr.value, int)
        self.assertIsInstance(program.statements[1].expr.value, float)

    def test_binary_node_records_operator_position(self):
        program, _, _ = parse("x = 1 + 2;")
        op = program.statements[0].expr
        self.assertEqual((op.line, op.column), (1, 7))


class TestSyntaxErrors(unittest.TestCase):
    def test_missing_operand_reports_expected_set(self):
        _, _, syn = parse("x = 10 + ;")
        self.assertEqual(len(syn), 1)
        self.assertIn("Expected: NUMBER, IDENTIFIER or LEFT_PAREN", syn[0].message)
        self.assertEqual(syn[0].line, 1)

    def test_missing_semicolon_at_end_of_file(self):
        _, _, syn = parse("x = 10")
        self.assertEqual(len(syn), 1)
        self.assertIn("Missing semicolon", syn[0].message)
        self.assertEqual((syn[0].line, syn[0].column), (1, 7))

    def test_missing_semicolon_is_reported_on_the_previous_line(self):
        program, _, syn = parse("x = 10\ny = 5;")
        self.assertEqual(len(syn), 1)
        self.assertEqual((syn[0].line, syn[0].column), (1, 7))
        self.assertEqual(len(program.statements), 2)    # y = 5; was still parsed

    def test_missing_semicolon_before_print(self):
        _, _, syn = parse("x = 1\nprint(x);")
        self.assertEqual(len(syn), 1)
        self.assertIn("Missing semicolon", syn[0].message)

    def test_missing_closing_parenthesis_in_expression(self):
        _, _, syn = parse("x = (1 + 2;")
        self.assertEqual(len(syn), 1)
        self.assertIn("Missing closing parenthesis", syn[0].message)
        self.assertIn("RIGHT_PAREN", syn[0].message)

    def test_missing_closing_parenthesis_in_print(self):
        _, _, syn = parse("print(3 + 4;")
        self.assertIn("Missing closing parenthesis", syn[0].message)

    def test_missing_closing_parenthesis_at_end_of_file(self):
        _, _, syn = parse("print(3")
        self.assertIn("Missing closing parenthesis", syn[0].message)
        self.assertIn("end of input", syn[0].message)

    def test_missing_opening_parenthesis_after_print(self):
        _, _, syn = parse("print x;")
        self.assertIn("Expected: LEFT_PAREN", syn[0].message)

    def test_missing_assign(self):
        _, _, syn = parse("x 10;")
        self.assertIn("Expected: ASSIGN", syn[0].message)

    def test_statement_cannot_start_with_a_number(self):
        _, _, syn = parse("5 = x;")
        self.assertIn("Expected: IDENTIFIER or PRINT", syn[0].message)

    def test_empty_parentheses(self):
        _, _, syn = parse("x = ();")
        self.assertIn("Expected: NUMBER, IDENTIFIER or LEFT_PAREN", syn[0].message)

    def test_two_operators_in_a_row(self):
        _, _, syn = parse("x = 1 * / 2;")
        self.assertEqual(len(syn), 1)
        self.assertIn("DIVIDE", syn[0].message)

    def test_extra_closing_parenthesis(self):
        _, _, syn = parse("x = (1 + 2));")
        self.assertEqual(len(syn), 1)

    def test_unexpected_end_of_input(self):
        _, _, syn = parse("x =")
        self.assertIn("Unexpected end of input", syn[0].message)

    def test_error_string_format(self):
        _, _, syn = parse("x = 10 + ;")
        self.assertTrue(str(syn[0]).startswith("Syntax Error: "))
        self.assertIn("Line: 1", str(syn[0]))

    def test_error_recovery_reports_several_errors_and_keeps_good_statements(self):
        program, _, syn = parse("a = 1 +;\nb = 2;\nc = (3;\nprint(b);")
        self.assertEqual(len(syn), 2)
        self.assertEqual([e.line for e in syn], [1, 3])
        kinds = [type(s).__name__ for s in program.statements]
        self.assertEqual(kinds, ["Assign", "Print"])        # b = 2; and print(b);

    def test_expected_lists_match_first_sets(self):
        """The 'Expected:' lists in messages come from FIRST(Primary) and FIRST(Stmt)."""
        first = compute_first()
        self.assertEqual(set(EXPECT_OPERAND), first["Primary"])
        self.assertEqual(set(EXPECT_STATEMENT), first["Stmt"])


class TestRobustness(unittest.TestCase):
    def test_random_token_soup_never_hangs_or_crashes(self):
        """Fuzz: random token sequences must always finish and end with a list of errors."""
        rng = random.Random(415)
        types = [t for t in TokenType if t is not TokenType.EOF]
        for _ in range(500):
            n = rng.randint(0, 25)
            lexemes = {TokenType.NUMBER: "1", TokenType.IDENTIFIER: "a"}   # realistic lexemes
            toks = []
            for i in range(n):
                tt = rng.choice(types)
                toks.append(Token(tt, lexemes.get(tt, "?"), 1, i + 1))
            toks.append(Token(TokenType.EOF, "", 1, n + 1))
            parser = Parser(toks)
            parser.parse_program()          # must return, not raise or loop forever

    def test_reasonably_deep_nesting_is_accepted(self):
        depth = 50
        program, _, syn = parse("x = " + "(" * depth + "1" + ")" * depth + ";")
        self.assertEqual(syn, [])

    def test_absurdly_deep_nesting_gives_syntax_error_not_crash(self):
        depth = 5000
        program, _, syn = parse("x = " + "(" * depth + "1" + ")" * depth + ";\ny = 2;")
        self.assertTrue(any("nested too deeply" in e.message for e in syn))
        self.assertIn("Assign", [type(s).__name__ for s in program.statements])  # y = 2; survives

    def test_long_chain_of_unary_signs_gives_syntax_error_not_crash(self):
        _, _, syn = parse("x = " + "-" * 5000 + "1;")
        self.assertTrue(any("nested too deeply" in e.message for e in syn))

    def test_long_power_chain_gives_syntax_error_not_crash(self):
        _, _, syn = parse("x = " + "2 ^ " * 5000 + "2;")
        self.assertTrue(any("nested too deeply" in e.message for e in syn))

    def test_very_long_flat_expression_parses_and_prints(self):
        program, _, syn = parse("x = " + " + ".join(["1"] * 5000) + ";")
        self.assertEqual(syn, [])
        text = format_tree(program)
        self.assertIn("deeper levels not shown", text)     # the printout is cut off ...
        self.assertLess(len(text), 100_000)                # ... so it stays small

    def test_tree_text_stays_small_for_a_20000_term_chain(self):
        program, _, syn = parse("x = " + " + ".join(["1"] * 20000) + ";")
        self.assertEqual(syn, [])
        self.assertLess(len(format_tree(program)), 100_000)

    def test_normal_trees_are_never_cut(self):
        program, _, _ = parse("x = (1 + 2) * (3 + 4) - 5 ^ 2 ^ 2;")
        self.assertNotIn("not shown", format_tree(program))


class TestTreePrinter(unittest.TestCase):
    def test_tree_for_precedence_example(self):
        program, _, _ = parse("x = 2 + 3 * 4;")
        expected = (
            "Program\n"
            "└── Assign x\n"
            "    └── Add (+)\n"
            "        ├── Number 2\n"
            "        └── Multiply (*)\n"
            "            ├── Number 3\n"
            "            └── Number 4")
        self.assertEqual(format_tree(program), expected)

    def test_tree_for_right_associative_power(self):
        program, _, _ = parse("print(2 ^ 3 ^ 2);")
        expected = (
            "Program\n"
            "└── Print\n"
            "    └── Power (^)\n"
            "        ├── Number 2\n"
            "        └── Power (^)\n"
            "            ├── Number 3\n"
            "            └── Number 2")
        self.assertEqual(format_tree(program), expected)


if __name__ == "__main__":
    unittest.main()
