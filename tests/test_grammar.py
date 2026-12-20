"""Checks that the computed FIRST/FOLLOW sets match the hand-calculated ones in docs/first_follow.md."""
import unittest

from core.grammar import GRAMMAR, compute_first, compute_follow, check_ll1, EPSILON

EXPR_START = {"PLUS", "MINUS", "NUMBER", "IDENTIFIER", "LEFT_PAREN"}
AFTER_UNARY = {"MULTIPLY", "DIVIDE", "PLUS", "MINUS", "SEMICOLON", "RIGHT_PAREN"}


class TestGrammarSets(unittest.TestCase):
    def setUp(self):
        self.first = compute_first()
        self.follow = compute_follow(GRAMMAR, self.first)

    def test_first_sets(self):
        f = self.first
        self.assertEqual(f["Program"], {"IDENTIFIER", "PRINT", EPSILON})
        self.assertEqual(f["Stmt"], {"IDENTIFIER", "PRINT"})
        self.assertEqual(f["Expr"], EXPR_START)
        self.assertEqual(f["Term"], EXPR_START)
        self.assertEqual(f["Unary"], EXPR_START)
        self.assertEqual(f["Power"], {"NUMBER", "IDENTIFIER", "LEFT_PAREN"})
        self.assertEqual(f["PowerPrime"], {"POWER", EPSILON})
        self.assertEqual(f["ExprPrime"], {"PLUS", "MINUS", EPSILON})
        self.assertEqual(f["TermPrime"], {"MULTIPLY", "DIVIDE", EPSILON})
        self.assertEqual(f["Primary"], {"NUMBER", "IDENTIFIER", "LEFT_PAREN"})

    def test_follow_sets(self):
        w = self.follow
        self.assertEqual(w["Program"], {"EOF"})
        self.assertEqual(w["Stmt"], {"IDENTIFIER", "PRINT", "EOF"})
        self.assertEqual(w["Expr"], {"SEMICOLON", "RIGHT_PAREN"})
        self.assertEqual(w["Term"], {"PLUS", "MINUS", "SEMICOLON", "RIGHT_PAREN"})
        self.assertEqual(w["Unary"], AFTER_UNARY)
        self.assertEqual(w["Power"], AFTER_UNARY)
        self.assertEqual(w["PowerPrime"], AFTER_UNARY)
        self.assertEqual(w["Primary"], AFTER_UNARY | {"POWER"})

    def test_grammar_is_ll1(self):
        self.assertEqual(check_ll1(), [])

    def test_ll1_check_detects_conflict(self):
        """Sanity check of the checker itself: a deliberately bad grammar must be flagged."""
        bad = dict(GRAMMAR)
        bad["Stmt"] = [["Assignment"], ["Assignment"]]
        self.assertTrue(check_ll1(bad))


if __name__ == "__main__":
    unittest.main()
