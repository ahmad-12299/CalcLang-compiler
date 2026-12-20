"""CalcLang grammar as data, plus FIRST / FOLLOW / LL(1) computation.

This module does NOT parse anything. Its job is to *prove* (by computing it)
that the final grammar is suitable for a predictive recursive-descent parser.
The hand-written parser lives in parser.py.

Run it directly to print the tables:
    python -m core.grammar
"""

EPSILON = "ε"
END = "EOF"  # the scanner's EOF token plays the role of the '$' end marker

# Terminals are the TokenType names from tokens.py.
TERMINALS = {
    "IDENTIFIER", "NUMBER", "PLUS", "MINUS", "MULTIPLY", "DIVIDE", "POWER",
    "ASSIGN", "LEFT_PAREN", "RIGHT_PAREN", "SEMICOLON", "PRINT", END,
}

# Final (LL(1)) grammar. Each non-terminal maps to a list of alternatives;
# each alternative is a list of symbols. [] means the empty production (ε).
GRAMMAR: dict[str, list[list[str]]] = {
    "Program":    [["StmtList"]],
    "StmtList":   [["Stmt", "StmtList"], []],
    "Stmt":       [["Assignment"], ["PrintStmt"]],
    "Assignment": [["IDENTIFIER", "ASSIGN", "Expr", "SEMICOLON"]],
    "PrintStmt":  [["PRINT", "LEFT_PAREN", "Expr", "RIGHT_PAREN", "SEMICOLON"]],
    "Expr":       [["Term", "ExprPrime"]],
    "ExprPrime":  [["PLUS", "Term", "ExprPrime"], ["MINUS", "Term", "ExprPrime"], []],
    "Term":       [["Unary", "TermPrime"]],
    "TermPrime":  [["MULTIPLY", "Unary", "TermPrime"], ["DIVIDE", "Unary", "TermPrime"], []],
    "Unary":      [["PLUS", "Unary"], ["MINUS", "Unary"], ["Power"]],
    "Power":      [["Primary", "PowerPrime"]],
    "PowerPrime": [["POWER", "Unary"], []],
    "Primary":    [["NUMBER"], ["IDENTIFIER"], ["LEFT_PAREN", "Expr", "RIGHT_PAREN"]],
}
START = "Program"


def compute_first(grammar=GRAMMAR) -> dict[str, set[str]]:
    """FIRST(A) = set of terminals that can begin a string derived from A.
    ε is included if A can derive the empty string.
    Algorithm: repeat until nothing changes (fixed-point iteration)."""
    first = {nt: set() for nt in grammar}
    changed = True
    while changed:
        changed = False
        for nt, alternatives in grammar.items():
            for alt in alternatives:
                before = len(first[nt])
                first[nt] |= first_of_sequence(alt, first)
                if len(first[nt]) != before:
                    changed = True
    return first


def first_of_sequence(seq: list[str], first: dict[str, set[str]]) -> set[str]:
    """FIRST of a sequence X1 X2 ... Xn."""
    result: set[str] = set()
    for symbol in seq:
        if symbol in TERMINALS:
            result.add(symbol)
            return result
        result |= first[symbol] - {EPSILON}
        if EPSILON not in first[symbol]:
            return result
    result.add(EPSILON)  # every symbol was nullable (or the sequence is empty)
    return result


def compute_follow(grammar=GRAMMAR, first=None) -> dict[str, set[str]]:
    """FOLLOW(A) = set of terminals that can appear right after A.
    Rules: (1) END is in FOLLOW(start).
           (2) For B -> α A β : add FIRST(β)\\{ε} to FOLLOW(A).
           (3) For B -> α A  or  B -> α A β with ε in FIRST(β): add FOLLOW(B) to FOLLOW(A)."""
    first = first or compute_first(grammar)
    follow = {nt: set() for nt in grammar}
    follow[START].add(END)
    changed = True
    while changed:
        changed = False
        for nt, alternatives in grammar.items():
            for alt in alternatives:
                for i, symbol in enumerate(alt):
                    if symbol in TERMINALS:
                        continue
                    beta_first = first_of_sequence(alt[i + 1:], first)
                    before = len(follow[symbol])
                    follow[symbol] |= beta_first - {EPSILON}
                    if EPSILON in beta_first:
                        follow[symbol] |= follow[nt]
                    if len(follow[symbol]) != before:
                        changed = True
    return follow


def check_ll1(grammar=GRAMMAR) -> list[str]:
    """Return a list of LL(1) conflicts (empty list = grammar is LL(1)).
    For every non-terminal with several alternatives, the predict sets
    of those alternatives must be pairwise disjoint."""
    first = compute_first(grammar)
    follow = compute_follow(grammar, first)
    conflicts = []
    for nt, alternatives in grammar.items():
        predict_sets = []
        for alt in alternatives:
            f = first_of_sequence(alt, first)
            predict = (f - {EPSILON}) | (follow[nt] if EPSILON in f else set())
            predict_sets.append(predict)
        for i in range(len(predict_sets)):
            for j in range(i + 1, len(predict_sets)):
                overlap = predict_sets[i] & predict_sets[j]
                if overlap:
                    conflicts.append(f"{nt}: alternatives {i+1} and {j+1} overlap on {sorted(overlap)}")
    return conflicts


def _show(title: str, table: dict[str, set[str]]) -> None:
    print(title)
    for nt in GRAMMAR:
        print(f"  {nt:<11} = {{ {', '.join(sorted(table[nt]))} }}")


if __name__ == "__main__":
    f = compute_first()
    _show("FIRST sets:", f)
    _show("FOLLOW sets:", compute_follow(GRAMMAR, f))
    problems = check_ll1()
    print("LL(1) conflicts:", problems if problems else "none -> grammar is LL(1)")
