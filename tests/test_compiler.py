"""Tests for the code generator (core/codegen.py) and the virtual machine (core/vm.py).

The expected instruction lists below were worked out by hand from the language rules.
The compiler path (codegen + VM) must also give exactly the same results and errors as
the interpreter path (evaluator) on every program of tests/cases.py and on random ones.
"""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cases import INVALID, MULTI_LEXICAL, MULTI_SYNTAX, VALID  # noqa: E402
from core.codegen import Instruction, format_listing, generate  # noqa: E402
from core.errors import RuntimeError_  # noqa: E402
from core.pipeline import analyze  # noqa: E402
from core.symbol_table import SymbolTable  # noqa: E402
from core.vm import VirtualMachine  # noqa: E402


def code_of(source: str) -> list[str]:
    result = analyze(source, "compile")
    assert not result.errors, result.errors
    return [str(i) for i in result.bytecode]


class TestCodeGeneration(unittest.TestCase):
    def test_precedence_in_assignment(self):
        self.assertEqual(code_of("x = 2 + 3 * 4;"),
                         ["PUSH 2", "PUSH 3", "PUSH 4", "MUL", "ADD", "STORE x"])

    def test_power_is_right_associative(self):
        self.assertEqual(code_of("print(2 ^ 3 ^ 2);"),
                         ["PUSH 2", "PUSH 3", "PUSH 2", "POW", "POW", "PRINT"])

    def test_subtraction_is_left_associative(self):
        self.assertEqual(code_of("print(10 - 3 - 2);"),
                         ["PUSH 10", "PUSH 3", "SUB", "PUSH 2", "SUB", "PRINT"])

    def test_unary_minus_applies_after_power(self):
        self.assertEqual(code_of("print(-2 ^ 2);"), ["PUSH 2", "PUSH 2", "POW", "NEG", "PRINT"])

    def test_unary_plus_generates_nothing(self):
        self.assertEqual(code_of("print(+5);"), ["PUSH 5", "PRINT"])

    def test_parentheses_change_the_order(self):
        self.assertEqual(code_of("print((1 + 2) * 3);"),
                         ["PUSH 1", "PUSH 2", "ADD", "PUSH 3", "MUL", "PRINT"])

    def test_variables_and_division(self):
        self.assertEqual(code_of("a = 8; print(a / 2);"),
                         ["PUSH 8", "STORE a", "LOAD a", "PUSH 2", "DIV", "PRINT"])

    def test_decimal_literal_stays_a_float(self):
        result = analyze("print(1.5);", "compile")
        self.assertEqual(result.bytecode[0].arg, 1.5)

    def test_instructions_remember_their_source_position(self):
        result = analyze("x = 1;\nprint(x / 0);", "compile")
        divide = next(i for i in result.bytecode if i.opcode == "DIV")
        self.assertEqual((divide.line, divide.column), (2, 9))

    def test_empty_program_has_no_instructions(self):
        result = analyze("", "compile")
        self.assertEqual(result.bytecode, [])
        self.assertEqual(result.output, [])
        self.assertEqual(result.errors, [])
        self.assertIn("no instructions", result.bytecode_text)

    def test_listing_format(self):
        listing = format_listing([Instruction("PUSH", 7, 1, 7), Instruction("PRINT", None, 1, 1)])
        self.assertIn("0000  PUSH 7", listing)
        self.assertIn("0001  PRINT", listing)
        self.assertIn("line 1, col 7", listing)

    def test_very_long_chain_does_not_hit_the_recursion_limit(self):
        source = "print(" + " + ".join(["1"] * 20000) + ");"
        result = analyze(source, "compile")
        self.assertEqual(result.errors, [])
        self.assertEqual(result.output, ["20000"])
        self.assertEqual(len(result.bytecode), 20000 + 19999 + 1)


class TestVirtualMachine(unittest.TestCase):
    def test_runs_hand_written_code(self):
        code = [Instruction("PUSH", 6, 1, 1), Instruction("PUSH", 7, 1, 1),
                Instruction("MUL", None, 1, 1), Instruction("PRINT", None, 1, 1)]
        output, errors = VirtualMachine(SymbolTable()).run(code)
        self.assertEqual((output, errors), (["42"], []))

    def test_runtime_error_keeps_earlier_output_and_variables(self):
        result = analyze("a = 4; print(a); b = a / 0; print(99);", "compile")
        self.assertEqual(result.output, ["4"])
        self.assertEqual([e.message for e in result.errors], ["Division by zero."])
        self.assertEqual([s.name for s in result.symbols], ["a"])

    def test_undefined_variable_error_has_position(self):
        result = analyze("print(y);", "compile")
        error = result.errors[0]
        self.assertEqual((error.message, error.line, error.column),
                         ("Variable 'y' is not defined.", 1, 7))

    def test_huge_power_is_refused_instead_of_freezing(self):
        result = analyze("print(9 ^ 9 ^ 9);", "compile")
        self.assertEqual(result.output, [])
        self.assertEqual(result.errors[0].message, "Result is too large to calculate.")

    def test_unknown_instruction_is_a_programming_error(self):
        with self.assertRaises(ValueError):
            VirtualMachine(SymbolTable()).run([Instruction("JUMP", None, 1, 1)])

    def test_symbol_table_is_filled(self):
        result = analyze("x = 10; y = x / 4;", "compile")
        self.assertEqual([(s.name, s.value, s.type_name) for s in result.symbols],
                         [("x", 10, "int"), ("y", 2.5, "float")])


class TestCompilerStagePolicy(unittest.TestCase):
    def test_lexical_error_stops_before_code_generation(self):
        result = analyze("x = 10 @ 5;", "compile")
        self.assertFalse(result.parsed)
        self.assertFalse(result.compiled)
        self.assertEqual(result.bytecode, [])
        self.assertEqual(result.status, ("Compilation stopped: 1 lexical error", "error"))

    def test_syntax_error_stops_before_code_generation(self):
        result = analyze("print(3 + 4;", "compile")
        self.assertTrue(result.parsed)
        self.assertFalse(result.compiled)
        self.assertFalse(result.executed)
        self.assertEqual(result.status, ("Compilation failed: 1 syntax error", "error"))

    def test_success_status_mentions_instruction_count(self):
        result = analyze("print(1 + 2);", "compile")
        self.assertEqual(result.status,
                         ("Compiled to 4 instructions; ran with 1 line of output", "ok"))

    def test_interpreter_stage_does_not_generate_code(self):
        result = analyze("print(1);", "run")
        self.assertFalse(result.compiled)
        self.assertEqual(result.bytecode, [])


class TestCompilerMatchesInterpreter(unittest.TestCase):
    def assert_same(self, source):
        run, comp = analyze(source, "run"), analyze(source, "compile")
        self.assertEqual(comp.output, run.output, source)
        self.assertEqual([(e.kind, e.message, e.line, e.column) for e in comp.errors],
                         [(e.kind, e.message, e.line, e.column) for e in run.errors], source)
        self.assertEqual([(s.name, s.value, s.type_name) for s in comp.symbols],
                         [(s.name, s.value, s.type_name) for s in run.symbols], source)

    def test_all_valid_cases_give_the_hand_worked_output(self):
        for case_id, feature, source, expected in VALID:
            with self.subTest(case=case_id, feature=feature):
                result = analyze(source, "compile")
                self.assertEqual(result.errors, [])
                self.assertEqual(result.output, expected)

    def test_all_invalid_cases_report_the_same_errors_as_the_interpreter(self):
        for case in INVALID:
            with self.subTest(case=case[0]):
                self.assert_same(case[2])
        for case in (MULTI_LEXICAL, MULTI_SYNTAX):
            with self.subTest(case=case[0]):
                self.assert_same(case[2])

    def test_random_programs_agree(self):
        rng = random.Random(415)
        numbers = ["0", "1", "2", "3", "7", "10", "0.5", "2.5", "100"]

        def expr(depth):
            if depth == 0 or rng.random() < 0.25:
                return rng.choice(numbers + ["a", "b"])
            kind = rng.random()
            if kind < 0.15:
                return rng.choice(["-", "+"]) + expr(depth - 1)
            if kind < 0.3:
                return "(" + expr(depth - 1) + ")"
            return f"{expr(depth - 1)} {rng.choice('+-*/^')} {expr(depth - 1)}"

        for _ in range(800):
            source = f"a = {rng.choice(numbers)}; b = 3; print({expr(4)}); print({expr(3)});"
            with self.subTest(source=source):
                self.assert_same(source)


if __name__ == "__main__":
    unittest.main()
