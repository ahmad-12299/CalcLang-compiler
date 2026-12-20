"""The master table of end-to-end test programs.

Used by:
  * tests/test_integration.py     (runs every case through the real pipeline)
  * tools/make_test_table.py      (writes docs/test_cases.md from the REAL results)

Every expected value below was worked out by hand (from the language rules), not
copied from the program's output.

VALID case   : (id, feature, source, expected_output_lines)
INVALID case : (id, feature, source, phase, message_fragment, line, column)
               phase is "lexical", "syntax" or "runtime".
"""

VALID = [
    ("V01", "Simple addition",              "print(7 + 5);", ["12"]),
    ("V02", "Subtraction",                  "print(20 - 8);", ["12"]),
    ("V03", "Multiplication",               "print(6 * 7);", ["42"]),
    ("V04", "Division (exact)",             "print(84 / 4);", ["21"]),
    ("V05", "Division (fraction)",          "print(7 / 2);", ["3.5"]),
    ("V06", "Exponentiation",               "print(2 ^ 10);", ["1024"]),
    ("V07", "Parentheses",                  "print((10 + 5) * 2);", ["30"]),
    ("V08", "Precedence: * before +",       "print(2 + 3 * 4);", ["14"]),
    ("V09", "Precedence: ^ before *",       "print(2 * 3 ^ 2);", ["18"]),
    ("V10", "Left-assoc subtraction",       "print(10 - 3 - 2);", ["5"]),
    ("V11", "Left-assoc division",          "print(100 / 10 / 5);", ["2"]),
    ("V12", "Right-assoc exponent",         "x = 2 ^ 3 ^ 2; print(x);", ["512"]),
    ("V13", "Variable assignment",          "x = 10; print(x);", ["10"]),
    ("V14", "Assignment sheet example 1",   "x = 10; y = 5; z = x + y * 2; print(z);", ["20"]),
    ("V15", "Multiple statements",          "a = 1; b = 2; print(a); print(b); print(a + b);", ["1", "2", "3"]),
    ("V16", "Variable re-assignment",       "n = 5; n = n * 2; print(n);", ["10"]),
    ("V17", "Unary minus",                  "print(-5 + 8);", ["3"]),
    ("V18", "Unary minus below ^",          "print(-2 ^ 2);", ["-4"]),
    ("V19", "Negative exponent",            "print(2 ^ -2);", ["0.25"]),
    ("V20", "Decimal numbers",              "print(1.5 + 2.5);", ["4"]),
    ("V21", "Float rounding for display",   "print(0.1 + 0.2);", ["0.3"]),
    ("V22", "Nested parentheses",           "print(((1 + 2) * (3 + 4)) - 1);", ["20"]),
    ("V23", "Assignment sheet example 2",   "a = (10 + 5) * 2; print(a);", ["30"]),
    ("V24", "Assignment sheet example 3",   "x = 2 ^ 3 ^ 2; print(x);", ["512"]),
    ("V25", "Assignment sheet example 4",   "a = 10; b = 20; c = a + b * 2; print(c);", ["50"]),
    ("V26", "Whitespace and newlines",      "x   =\n  4 ;\n\n print( x * x ) ;", ["16"]),
    ("V27", "Empty program",                "", []),
    ("V28", "No spaces at all",             "x=3;y=4;print(x*x+y*y);", ["25"]),
    ("V29", "Underscores and digits in names", "total_1 = 3; _x = total_1 * 3; print(_x);", ["9"]),
    ("V30", "Names are case-sensitive",     "a = 1; A = 2; print(a); print(A);", ["1", "2"]),
    ("V31", "Anything to the power 0",      "print(5 ^ 0);", ["1"]),
    ("V32", "Large integer (no overflow)",  "print(2 ^ 64);", ["18446744073709551616"]),
    ("V33", "Variables inside power",       "r = 3; print(3 * r ^ 2);", ["27"]),
    ("V34", "Double unary minus",           "print(--4);", ["4"]),
    ("V35", "Subtract a negative",          "print(3 - -2);", ["5"]),
]

INVALID = [
    # ---- lexical errors -------------------------------------------------------------------
    ("I01", "Invalid character",             "x = 10 @ 5;", "lexical", "Invalid character: @", 1, 8),
    ("I02", "Invalid character, line 2",     "x = 1;\ny = #;", "lexical", "Invalid character: #", 2, 5),
    ("I03", "Malformed number: trailing dot", "x = 3.;", "lexical", "Malformed numeric literal: 3.", 1, 5),
    ("I04", "Malformed number: two dots",    "x = 1.2.3;", "lexical", "Malformed numeric literal: 1.2.3", 1, 5),
    ("I05", "Malformed number: digits+letters", "z = 12abc;", "lexical", "Malformed numeric literal: 12abc", 1, 5),
    # ---- syntax errors ----------------------------------------------------------------------
    ("I06", "Missing semicolon (end of file)", "x = 10", "syntax", "Missing semicolon", 1, 7),
    ("I07", "Missing semicolon (next line)", "x = 10\ny = 5;", "syntax", "Missing semicolon", 1, 7),
    ("I08", "Missing ) in print",            "print(3 + 4;", "syntax", "Missing closing parenthesis", 1, 12),
    ("I09", "Missing ) in expression",       "x = (1 + 2;", "syntax", "Missing closing parenthesis", 1, 11),
    ("I10", "Missing operand",               "x = 10 + ;", "syntax", "Expected: NUMBER, IDENTIFIER or LEFT_PAREN", 1, 10),
    ("I11", "Two operators in a row",        "x = 1 * / 2;", "syntax", "Unexpected DIVIDE", 1, 9),
    ("I12", "Empty parentheses",             "x = ();", "syntax", "Unexpected RIGHT_PAREN", 1, 6),
    ("I13", "Missing '='",                   "x 10;", "syntax", "Expected: ASSIGN", 1, 3),
    ("I14", "Missing ( after print",         "print x;", "syntax", "Expected: LEFT_PAREN", 1, 7),
    ("I15", "Statement starts with a number", "5 = x;", "syntax", "Expected: IDENTIFIER or PRINT", 1, 1),
    ("I16", "Extra closing parenthesis",     "x = (1 + 2));", "syntax", "Missing semicolon", 1, 12),
    ("I17", "Expression starts with operator", "x = * 3;", "syntax", "Unexpected MULTIPLY", 1, 5),
    ("I18", "print() without argument",      "print();", "syntax", "Unexpected RIGHT_PAREN", 1, 7),
    ("I19", "Unclosed ( at end of file",     "x = (1 + 2", "syntax", "Missing closing parenthesis", 1, 11),
    # ---- runtime errors ----------------------------------------------------------------------
    ("I20", "Undefined variable",            "print(y);", "runtime", "Variable 'y' is not defined.", 1, 7),
    ("I21", "Undefined variable in its own definition", "x = x + 1;", "runtime", "Variable 'x' is not defined.", 1, 5),
    ("I22", "Division by zero",              "x = 10 / 0;", "runtime", "Division by zero.", 1, 8),
    ("I23", "Division by zero via variable", "a = 0;\nprint(5 / a);", "runtime", "Division by zero.", 2, 9),
    ("I24", "Zero to a negative power",      "x = 0 ^ -1;", "runtime", "Division by zero", 1, 7),
    ("I25", "Result too large",              "x = 9 ^ 9 ^ 9;", "runtime", "too large", 1, 7),
    ("I26", "Negative base, fractional exponent", "x = (-8) ^ 0.5;", "runtime", "negative number to a fractional power", 1, 10),
]

# Several errors in one program (all reported in one run).
MULTI_LEXICAL = ("M01", "Three lexical errors in one run",
                 "x = 10 @ 5;\ny = 3.;\nz = 12abc;",
                 [("Invalid character: @", 1, 8),
                  ("Malformed numeric literal: 3.", 2, 5),
                  ("Malformed numeric literal: 12abc", 3, 5)])

MULTI_SYNTAX = ("M02", "Three syntax errors, valid statements still parsed",
                "a = 1 +;\nb = 2\nc = (3;\nprint(b);\nx = 2 ^ 3 ^ 2;",
                [("Expected: NUMBER, IDENTIFIER or LEFT_PAREN", 1, 8),
                 ("Missing semicolon", 2, 6),
                 ("Missing closing parenthesis", 3, 7)])
