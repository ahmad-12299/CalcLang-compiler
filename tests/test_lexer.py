"""Tests for the DFA scanner (core/lexer.py). Run: python -m unittest discover tests"""
import unittest

from core.lexer import Lexer, classify, CharClass
from core.tokens import TokenType as T


def scan(src):
    return Lexer(src).scan()


def types(src):
    tokens, _ = scan(src)
    return [t.type for t in tokens]


class TestValidTokens(unittest.TestCase):
    def test_empty_source_gives_only_eof(self):
        tokens, errors = scan("")
        self.assertEqual([t.type for t in tokens], [T.EOF])
        self.assertEqual(errors, [])

    def test_whitespace_only(self):
        self.assertEqual(types("  \t\n\r\n  "), [T.EOF])

    def test_all_operators_and_delimiters(self):
        self.assertEqual(
            types("+ - * / ^ = ( ) ;"),
            [T.PLUS, T.MINUS, T.MULTIPLY, T.DIVIDE, T.POWER, T.ASSIGN,
             T.LEFT_PAREN, T.RIGHT_PAREN, T.SEMICOLON, T.EOF])

    def test_integer_and_decimal_numbers(self):
        tokens, errors = scan("10 3.14 0 007")
        self.assertEqual(errors, [])
        self.assertEqual([t.lexeme for t in tokens[:-1]], ["10", "3.14", "0", "007"])
        self.assertTrue(all(t.type is T.NUMBER for t in tokens[:-1]))

    def test_identifiers(self):
        tokens, errors = scan("x total _tmp a1 snake_case_2")
        self.assertEqual(errors, [])
        self.assertTrue(all(t.type is T.IDENTIFIER for t in tokens[:-1]))
        self.assertEqual([t.lexeme for t in tokens[:-1]],
                         ["x", "total", "_tmp", "a1", "snake_case_2"])

    def test_print_keyword_is_case_sensitive(self):
        self.assertEqual(types("print"), [T.PRINT, T.EOF])
        self.assertEqual(types("Print"), [T.IDENTIFIER, T.EOF])
        self.assertEqual(types("printer"), [T.IDENTIFIER, T.EOF])
        self.assertEqual(types("print2"), [T.IDENTIFIER, T.EOF])

    def test_full_assignment_statement(self):
        self.assertEqual(
            types("z = x + y * 2;"),
            [T.IDENTIFIER, T.ASSIGN, T.IDENTIFIER, T.PLUS, T.IDENTIFIER,
             T.MULTIPLY, T.NUMBER, T.SEMICOLON, T.EOF])

    def test_print_statement(self):
        self.assertEqual(
            types("print(z);"),
            [T.PRINT, T.LEFT_PAREN, T.IDENTIFIER, T.RIGHT_PAREN, T.SEMICOLON, T.EOF])

    def test_no_spaces_needed_between_tokens(self):
        self.assertEqual(
            types("a=1+2;"),
            [T.IDENTIFIER, T.ASSIGN, T.NUMBER, T.PLUS, T.NUMBER, T.SEMICOLON, T.EOF])

    def test_number_followed_directly_by_operator(self):
        tokens, errors = scan("12+3.5*2")
        self.assertEqual(errors, [])
        self.assertEqual([t.lexeme for t in tokens[:-1]], ["12", "+", "3.5", "*", "2"])

    def test_unary_minus_is_just_minus_token(self):
        self.assertEqual(types("-5"), [T.MINUS, T.NUMBER, T.EOF])


class TestPositions(unittest.TestCase):
    def test_line_and_column_of_each_token(self):
        tokens, _ = scan("x = 10;\n  y = 5;")
        got = [(t.lexeme, t.line, t.column) for t in tokens[:-1]]
        self.assertEqual(got, [
            ("x", 1, 1), ("=", 1, 3), ("10", 1, 5), (";", 1, 7),
            ("y", 2, 3), ("=", 2, 5), ("5", 2, 7), (";", 2, 8),
        ])

    def test_eof_position(self):
        tokens, _ = scan("x\n")
        self.assertEqual((tokens[-1].type, tokens[-1].line, tokens[-1].column), (T.EOF, 2, 1))

    def test_windows_line_endings(self):
        tokens, _ = scan("a;\r\nb;")
        b = [t for t in tokens if t.lexeme == "b"][0]
        self.assertEqual((b.line, b.column), (2, 1))


class TestLexicalErrors(unittest.TestCase):
    def test_invalid_character(self):
        tokens, errors = scan("x = 10 @ 5;")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].message, "Invalid character: @")
        self.assertEqual((errors[0].line, errors[0].column), (1, 8))
        # scanning continued after the error
        self.assertEqual(tokens[-2].type, T.SEMICOLON)

    def test_invalid_character_on_line_two(self):
        _, errors = scan("x = 1;\ny = @;")
        self.assertEqual((errors[0].line, errors[0].column), (2, 5))
        self.assertEqual(str(errors[0]), "Lexical Error: Invalid character: @  Line: 2  Column: 5")

    def test_several_invalid_characters_all_reported(self):
        _, errors = scan("# $ %")
        self.assertEqual([e.message for e in errors],
                         ["Invalid character: #", "Invalid character: $", "Invalid character: %"])

    def test_leading_dot_is_invalid_character(self):
        tokens, errors = scan(".5")
        self.assertEqual(errors[0].message, "Invalid character: .")
        self.assertEqual([t.type for t in tokens], [T.NUMBER, T.EOF])  # the 5 is still scanned

    def test_trailing_dot_number(self):
        _, errors = scan("x = 3.;")
        self.assertEqual(errors[0].message, "Malformed numeric literal: 3.")
        self.assertEqual((errors[0].line, errors[0].column), (1, 5))

    def test_trailing_dot_keeps_following_semicolon(self):
        tokens, _ = scan("3.;")
        self.assertEqual([t.type for t in tokens], [T.SEMICOLON, T.EOF])

    def test_trailing_dot_at_end_of_file(self):
        tokens, errors = scan("3.")
        self.assertEqual(errors[0].message, "Malformed numeric literal: 3.")
        self.assertEqual([t.type for t in tokens], [T.EOF])

    def test_two_decimal_points(self):
        _, errors = scan("1.2.3")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].message, "Malformed numeric literal: 1.2.3")

    def test_number_glued_to_letters(self):
        _, errors = scan("z = 12abc;")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].message, "Malformed numeric literal: 12abc")

    def test_fraction_glued_to_letters(self):
        _, errors = scan("1.5x")
        self.assertEqual(errors[0].message, "Malformed numeric literal: 1.5x")

    def test_dot_followed_by_letter(self):
        _, errors = scan("3.x")
        self.assertEqual(errors[0].message, "Malformed numeric literal: 3.x")

    def test_malformed_number_does_not_swallow_next_statement(self):
        tokens, errors = scan("a = 12abc;\nb = 2;")
        self.assertEqual(len(errors), 1)
        lexemes = [t.lexeme for t in tokens]
        self.assertEqual(lexemes, ["a", "=", ";", "b", "=", "2", ";", ""])

    def test_non_ascii_letter_is_invalid(self):
        _, errors = scan("é = 1;")
        self.assertEqual(errors[0].message, "Invalid character: é")

    def test_tokens_always_end_with_eof_even_with_errors(self):
        tokens, errors = scan("@@@")
        self.assertEqual(len(errors), 3)
        self.assertEqual(tokens[-1].type, T.EOF)


class TestDfaPieces(unittest.TestCase):
    def test_classify(self):
        self.assertIs(classify("a"), CharClass.LETTER)
        self.assertIs(classify("_"), CharClass.LETTER)
        self.assertIs(classify("7"), CharClass.DIGIT)
        self.assertIs(classify("."), CharClass.DOT)
        self.assertIs(classify("^"), CharClass.OPERATOR)
        self.assertIs(classify("\n"), CharClass.WHITESPACE)
        self.assertIs(classify("@"), CharClass.OTHER)
        self.assertIs(classify(None), CharClass.EOF)

    def test_scanner_can_be_reused(self):
        lx = Lexer("x;")
        first = lx.scan()
        second = lx.scan()
        self.assertEqual([t.type for t in first[0]], [t.type for t in second[0]])


if __name__ == "__main__":
    unittest.main()
