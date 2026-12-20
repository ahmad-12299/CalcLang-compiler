# 30 Viva Questions with Simple Answers

Answers are written in simple English and describe **this** project. Learn the idea, then say it in your own words.

---

**1. What is the difference between a compiler and an interpreter?**
A compiler translates the whole program into another form (such as machine code) before it runs. An interpreter reads the program and carries out its instructions directly. My project is a compiler: after scanning and parsing it generates code for a virtual stack machine, and a virtual machine runs that code. It also has an interpreter path (the Run / Interpret button) that evaluates the tree directly, so I can compare the two.

**2. What are the phases of your project?**
Four: (1) lexical analysis, where the DFA scanner turns characters into tokens; (2) syntax analysis, where the recursive-descent parser checks the grammar and builds a parse tree; (3) code generation, where the tree is translated into stack-machine instructions; (4) execution, where the virtual machine runs those instructions using a symbol table for variables. A direct evaluator can also compute results from the tree.

**3. What is a token, a lexeme and a pattern?**
A token is a category of text, like `NUMBER`. A lexeme is the actual text, like `3.14`. A pattern is the rule that describes all lexemes of a token, like `digit+ ( . digit+ )?` for `NUMBER`.

**4. What is a DFA and why is it used for scanning?**
A DFA (deterministic finite automaton) is a machine with a finite set of states. For each state and input character there is at most one next state. Token patterns are regular, and regular patterns can be recognised by a DFA, which reads each character once, so scanning is fast and simple.

**5. Explain the states of your DFA.**
S0 START (between tokens), S1 IN_IDENTIFIER (accepting), S2 IN_INTEGER (accepting), S3 AFTER_DOT (not accepting, a digit must follow), S4 IN_FRACTION (accepting), S5 OPERATOR (accepting, one-character tokens) and a dead ERROR state. The table is the dictionary `TRANSITIONS` in `core/lexer.py`.

**6. How do you recognise the keyword `print`?**
The DFA first accepts it as an identifier. Then the scanner looks the lexeme up in a keyword table. If it is there, the token type becomes `PRINT`. So `print` is a keyword but `printer` and `Print` are identifiers.

**7. How do you detect malformed numbers? Give examples.**
From S2 a letter goes to the error state (`12abc`). From S3, anything except a digit is an error (`3.` or `3.x`). From S4 a second dot or a letter is an error (`1.2.3`, `1.5x`). The scanner then swallows the rest of the bad word and reports one error with line and column.

**8. What does it mean that the scanner "backs up"?**
The scanner has to read one character past the end of a token to know the token has ended. For example, in `12+3` it only knows `12` is finished when it sees `+`. That `+` is not part of the number, so it is not consumed: it is read again as the start of the next token.

**9. What is a context-free grammar? Show yours.**
A CFG has terminals (tokens), non-terminals, a start symbol and production rules. Mine has 13 non-terminals and 24 productions, for example `Expr -> Term Expr'`, `Expr' -> + Term Expr' | - Term Expr' | epsilon`, and `Primary -> NUMBER | IDENTIFIER | ( Expr )`. The full list is in Section 9 of the report.

**10. What is ambiguity? Where was it in your grammar?**
A grammar is ambiguous if one string has two different parse trees. My first grammar `Expr -> Expr + Expr | Expr * Expr | ...` gave two trees for `2 + 3 * 4`, one giving 14 and one giving 20. I removed it by using one non-terminal per precedence level.

**11. What is left recursion and why is it a problem?**
A rule like `Expr -> Expr + Term` starts with itself. In recursive descent, `parse_expr()` would call `parse_expr()` as its first step, forever. So top-down parsers need left recursion removed.

**12. How did you remove left recursion?**
Rule: `A -> A alpha | beta` becomes `A -> beta A'` and `A' -> alpha A' | epsilon`. So `Expr -> Expr + Term | Term` became `Expr -> Term Expr'` and `Expr' -> + Term Expr' | epsilon`. I did the same for `Term` and `StmtList`.

**13. Explain the operator precedence in your grammar.**
Tightest first: parentheses, then `^`, then unary `+`/`-`, then `*` and `/`, then `+` and `-`. A tighter operator sits deeper in the grammar (`Expr` calls `Term`, which calls `Unary`, which calls `Power`), so it is evaluated first. Unary minus is below `^`, so `-2 ^ 2` is `-4`.

**14. Why is `^` right-associative and how did you implement it?**
Mathematically `2^3^2` means `2^(3^2) = 512`, not `(2^3)^2 = 64`. In the grammar, `Power' -> ^ Unary` puts the recursion on the right. In the code, `parse_power` calls `parse_unary` for the exponent, which leads back to `parse_power`, so the right part is parsed first.

**15. The grammar after transformation looks right-leaning. How are `+` and `-` still left-associative?**
The parser builds the tree in a loop, not by recursion. It takes the first term as `left`; each `+ term` it meets becomes `Binary(left, +, term)` and becomes the new `left`. So `10 - 3 - 2` becomes `((10 - 3) - 2)`.

**16. What are FIRST and FOLLOW? Give an example.**
FIRST(A) is the set of terminals that can start a string derived from A. FOLLOW(A) is the set of terminals that can come right after A. Example: FIRST(Primary) = {NUMBER, IDENTIFIER, LEFT_PAREN}. FOLLOW(Expr) = {SEMICOLON, RIGHT_PAREN}, because an expression ends at a `;` or a `)`.

**17. What is LL(1) and is your grammar LL(1)?**
LL(1) means the parser reads left to right, builds a leftmost derivation, and needs one token of lookahead to choose a rule. That works when the predict sets of the alternatives of each non-terminal do not overlap. I checked every non-terminal, by hand and by program, and found no overlap, so yes.

**18. What is recursive-descent parsing? Why is there no backtracking?**
One function per non-terminal; each function looks at the current token, picks the rule and calls the functions for the right-hand side. There is no backtracking because the grammar is LL(1): the current token always tells the parser which rule to use.

**19. How do you report syntax errors? How is a missing semicolon reported?**
Each error says what was found, what was expected (taken from the FIRST sets), and the line and column. For a missing semicolon, the position is the end of the previous token, because that is where the user forgot it, and it may be on an earlier line than the next token.

**20. What is panic-mode error recovery?**
After a syntax error the parser skips tokens until just after the next `;` and then continues. That lets it report several errors in one run instead of stopping at the first. If only a semicolon is missing and the next token starts a new statement, it records the error and keeps going without skipping anything.

**21. What is the difference between a parse tree and an AST? Which do you show?**
A parse tree has a node for every grammar rule used, including helpers like `Expr'`. An AST (abstract syntax tree) keeps only the meaningful nodes: operators and operands. The Parsing tab shows the AST. The full derivations are in the report.

**22. How does the evaluator work, and why no `eval()`?**
It walks the tree: evaluate the children first, then apply the operator. The assignment forbids `eval()` because the project is about building the interpreter yourself. I use an explicit stack instead of recursion, so a very long expression such as `1+1+...+1` cannot cause a Python recursion error.

**23. What is a symbol table and what does yours store?**
A symbol table remembers information about names. Mine is a dictionary from variable name to a record with the name, value, type (`int` or `float`) and the line of the latest assignment. It supports insert, update, lookup, and reports an undefined variable.

**24. How do you handle division by zero, undefined variables and huge numbers?**
Before dividing, the evaluator checks whether the right side is zero and reports "Division by zero." with line and column. A lookup of an unknown name raises "Variable 'y' is not defined." For huge numbers, such as `9 ^ 9 ^ 9`, it estimates the size before computing and reports "too large" instead of freezing. It also rejects `(-8) ^ 0.5`, which Python would turn into a complex number.

**25. How is the GUI connected to the compiler, and how did you test the project?**
The GUI only calls one function, `analyze(source, stage)`, and displays the result, so there is no compiler logic in the GUI. Testing: 228 automated tests, including 63 end-to-end programs whose expected results I worked out by hand, a random test comparing 1,500 expressions with exact fraction arithmetic, and checks on the real window. I also broke the code on purpose to confirm that the tests fail when they should.

**26. What does your code generator produce?**
A list of stack-machine instructions: `PUSH n`, `LOAD x`, `STORE x`, `NEG`, `ADD`, `SUB`, `MUL`, `DIV`, `POW` and `PRINT`. For `x = 2 + 3 * 4;` it produces `PUSH 2, PUSH 3, PUSH 4, MUL, ADD, STORE x`.

**27. How does the generator know the right order?**
It walks the tree in post-order: operands first, then the operator. The parser already put higher-precedence operators deeper in the tree, so `3 * 4` is generated before the `+`.

**28. How does the virtual machine work?**
It has a stack. `PUSH` puts a number on the stack; an operator such as `ADD` pops two values and pushes the result; `STORE` pops a value into a variable; `PRINT` pops a value and outputs it. It stops at the first runtime error.

**29. Why is this a compiler and not just an interpreter?**
Because the program is first translated into a different language (bytecode) and only then executed. An interpreter would run the tree directly. I kept both paths, and tests check that they give the same answers on every test program and on 800 random programs.

**30. What is not done in your code generator?**
No optimisation (for example `2 + 3` is not folded into `5`), and the target is my own virtual machine, not native machine code for a real CPU.

---

## Extra follow-up questions examiners like

- **Trace `2 ^ 3 ^ 2` through the parser.** `parse_expression`, `parse_term`, `parse_unary`, `parse_power`: base is `2`; the next token is `^`, so it consumes it and calls `parse_unary` for the exponent. That call reaches `parse_power` again: base `3`, `^`, then `2`. So the tree is `2 ^ (3 ^ 2)`.
- **Why does `parse_primary` raise an error instead of returning nothing?** Because an operand must be there; if the token is not in FIRST(Primary) the program is invalid.
- **What would you change to add `while` loops?** Add tokens (`WHILE`, braces), new grammar rules for blocks and conditions, check the grammar is still LL(1), add AST nodes and a loop in the evaluator.
- **Is your scanner a real DFA or a regular expression?** A real DFA: states, a character-class alphabet, and a transition table; no regular-expression library is used.
- **What are the limitations?** No comments, conditions, loops, functions or strings; one global scope; first runtime error stops execution; numbers limited to about 1,200 digits.
