"""Tests for core/pipeline.py (the glue the GUI uses). Run: python -m unittest discover tests"""
import unittest

from core.pipeline import analyze


class TestStages(unittest.TestCase):
    def test_scan_only_runs_the_lexer(self):
        r = analyze("x = 1;", "scan")
        self.assertEqual(r.token_count, 4)
        self.assertFalse(r.parsed)
        self.assertFalse(r.executed)
        self.assertIsNone(r.program)

    def test_parse_runs_lexer_and_parser_but_not_evaluator(self):
        r = analyze("x = 1 + 2; print(x);", "parse")
        self.assertTrue(r.parsed)
        self.assertFalse(r.executed)
        self.assertIn("Add (+)", r.tree_text)
        self.assertEqual(r.output, [])
        self.assertEqual(r.symbols, [])

    def test_run_executes_everything(self):
        r = analyze("x = 10; y = 5; z = x + y * 2; print(z);", "run")
        self.assertEqual(r.output, ["20"])
        self.assertEqual([s.name for s in r.symbols], ["x", "y", "z"])
        self.assertEqual(r.errors, [])
        self.assertEqual(r.status, ("Run finished: 1 line of output", "ok"))

    def test_bad_stage_name_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze("x = 1;", "debug")


class TestErrorPolicy(unittest.TestCase):
    def test_lexical_error_stops_before_parsing(self):
        r = analyze("x = 10 @ 5;", "run")
        self.assertEqual(len(r.lexical_errors), 1)
        self.assertFalse(r.parsed)
        self.assertEqual(r.syntax_errors, [])       # no confusing follow-up error
        self.assertEqual(r.status, ("Run stopped: 1 lexical error", "error"))

    def test_scan_still_returns_tokens_when_there_are_lexical_errors(self):
        r = analyze("x = 10 @ 5;", "scan")
        self.assertEqual(r.token_count, 5)           # x = 10 5 ;
        self.assertEqual(r.status, ("Scan finished with 1 lexical error", "error"))

    def test_syntax_error_stops_before_evaluation(self):
        r = analyze("x = 10 + ; print(x);", "run")
        self.assertTrue(r.parsed)
        self.assertFalse(r.executed)
        self.assertEqual(len(r.syntax_errors), 1)
        self.assertEqual(r.output, [])
        self.assertEqual(r.status, ("Run stopped: 1 syntax error", "error"))

    def test_parse_stage_status_for_syntax_errors(self):
        r = analyze("x = ;", "parse")
        self.assertEqual(r.status, ("Parsing failed: 1 syntax error", "error"))

    def test_runtime_error_keeps_earlier_output_and_symbols(self):
        r = analyze("a = 2; print(a); b = a / 0; print(99);", "run")
        self.assertTrue(r.executed)
        self.assertEqual(r.output, ["2"])
        self.assertEqual([s.name for s in r.symbols], ["a"])
        self.assertEqual(len(r.runtime_errors), 1)
        self.assertEqual(r.status, ("Run stopped: runtime error", "error"))

    def test_errors_property_is_in_phase_order(self):
        r = analyze("x = 1 / 0;", "run")
        self.assertEqual([e.kind for e in r.errors], ["Runtime Error"])

    def test_several_errors_are_pluralised(self):
        r = analyze("@ # $", "scan")
        self.assertEqual(r.status[0], "Scan finished with 3 lexical errors")


class TestMisc(unittest.TestCase):
    def test_empty_source(self):
        r = analyze("", "run")
        self.assertEqual((r.output, r.errors), ([], []))
        self.assertEqual(r.status, ("Run finished: no output", "ok"))

    def test_scan_status(self):
        self.assertEqual(analyze("x = 1;", "scan").status, ("Scanned 4 tokens", "ok"))
        self.assertEqual(analyze(";", "scan").status, ("Scanned 1 token", "ok"))

    def test_analyze_never_raises_on_garbage(self):
        for src in ["(((", ")))", "print(", "x = = =", "\x00\x01", "😀", "1.2.3.4", "x" * 10000]:
            analyze(src, "run")      # must simply return


if __name__ == "__main__":
    unittest.main()
