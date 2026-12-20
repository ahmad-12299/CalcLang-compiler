"""End-to-end tests: every program in tests/cases.py goes through the real
pipeline (scanner -> parser -> evaluator). Run: python -m unittest discover tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # so 'cases' imports when run by path

from cases import INVALID, MULTI_LEXICAL, MULTI_SYNTAX, VALID  # noqa: E402
from core.pipeline import analyze  # noqa: E402

PHASE_KIND = {"lexical": "Lexical Error", "syntax": "Syntax Error", "runtime": "Runtime Error"}


class TestValidPrograms(unittest.TestCase):
    def test_every_valid_case(self):
        for case_id, feature, source, expected in VALID:
            with self.subTest(case=case_id, feature=feature):
                result = analyze(source, "run")
                self.assertEqual(result.errors, [], f"{case_id}: unexpected errors")
                self.assertEqual(result.output, expected)
                self.assertTrue(result.executed)

    def test_valid_programs_also_scan_and_parse_cleanly(self):
        for case_id, _, source, _ in VALID:
            with self.subTest(case=case_id):
                self.assertEqual(analyze(source, "scan").errors, [])
                parsed = analyze(source, "parse")
                self.assertEqual(parsed.errors, [])
                self.assertTrue(parsed.parsed)


class TestInvalidPrograms(unittest.TestCase):
    def test_every_invalid_case(self):
        for case_id, feature, source, phase, fragment, line, column in INVALID:
            with self.subTest(case=case_id, feature=feature):
                result = analyze(source, "run")
                self.assertTrue(result.errors, f"{case_id}: no error was reported")
                error = result.errors[0]
                self.assertEqual(error.kind, PHASE_KIND[phase], f"{case_id}: wrong phase")
                self.assertIn(fragment, error.message)
                self.assertEqual((error.line, error.column), (line, column),
                                 f"{case_id}: wrong position")

    def test_error_policy_per_phase(self):
        """Lexical errors stop before parsing; syntax errors stop before evaluation."""
        for case_id, _, source, phase, *_ in INVALID:
            with self.subTest(case=case_id):
                r = analyze(source, "run")
                if phase == "lexical":
                    self.assertFalse(r.parsed)
                    self.assertEqual(r.syntax_errors, [])
                elif phase == "syntax":
                    self.assertTrue(r.parsed)
                    self.assertFalse(r.executed)
                    self.assertEqual(r.output, [])
                else:
                    self.assertTrue(r.executed)

    def test_error_messages_follow_the_assignment_formats(self):
        r = analyze("x = 10 @ 5;", "run")
        self.assertEqual(str(r.errors[0]), "Lexical Error: Invalid character: @  Line: 1  Column: 8")
        r = analyze("x = 10 / 0;", "run")
        self.assertEqual(str(r.errors[0]), "Runtime Error: Division by zero.  Line: 1  Column: 8")
        r = analyze("print(y);", "run")
        self.assertIn("Variable 'y' is not defined.", str(r.errors[0]))
        r = analyze("x = 10 + ;", "run")
        self.assertIn("Expected: NUMBER, IDENTIFIER or LEFT_PAREN", str(r.errors[0]))

    def test_multiple_lexical_errors_in_one_run(self):
        _, _, source, expected = MULTI_LEXICAL
        r = analyze(source, "run")
        self.assertEqual([(e.message, e.line, e.column) for e in r.lexical_errors],
                         [(m, ln, c) for m, ln, c in expected])

    def test_multiple_syntax_errors_in_one_run(self):
        _, _, source, expected = MULTI_SYNTAX
        r = analyze(source, "parse")
        self.assertEqual(len(r.syntax_errors), len(expected))
        for error, (fragment, line, column) in zip(r.syntax_errors, expected):
            self.assertIn(fragment, error.message)
            self.assertEqual((error.line, error.column), (line, column))
        # Statements that could still be understood stay in the tree: 'b = 2' (its missing ';'
        # is recorded as an error but parsing continues), 'print(b);' and 'x = 2 ^ 3 ^ 2;'.
        # The two statements with unrecoverable errors ('a = 1 +;' and 'c = (3;') are dropped.
        self.assertEqual([type(s).__name__ for s in r.program.statements],
                         ["Assign", "Print", "Assign"])
        self.assertEqual([getattr(s, "name", None) for s in r.program.statements], ["b", None, "x"])


class TestExampleFiles(unittest.TestCase):
    """The five files in examples/ behave as documented."""

    def run_example(self, name):
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "examples", name)
        with open(path, encoding="utf-8") as f:
            return analyze(f.read(), "run")

    def test_basic(self):
        self.assertEqual(self.run_example("basic.calc").output, ["20"])

    def test_arithmetic(self):
        self.assertEqual(self.run_example("arithmetic.calc").output, ["4", "1", "512", "-4"])

    def test_variables(self):
        self.assertEqual(self.run_example("variables.calc").output, ["50", "11"])

    def test_parentheses(self):
        self.assertEqual(self.run_example("parentheses.calc").output, ["30", "21"])

    def test_errors_file_reports_lexical_errors_first(self):
        r = self.run_example("errors.calc")
        self.assertEqual([e.message for e in r.lexical_errors],
                         ["Invalid character: @", "Malformed numeric literal: 12abc"])


class TestNothingHardcoded(unittest.TestCase):
    """The same program with different numbers must give different, correct answers."""

    def test_results_change_with_inputs(self):
        for a, b in [(1, 2), (10, 5), (123, 456), (0, 9)]:
            r = analyze(f"x = {a}; y = {b}; print(x + y * 2); print(x * y);", "run")
            self.assertEqual(r.output, [str(a + b * 2), str(a * b)])


if __name__ == "__main__":
    unittest.main()
