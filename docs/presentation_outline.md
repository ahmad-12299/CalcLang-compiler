# Presentation Outline (12 slides, about 12 minutes plus questions)

Tip: use the diagrams in `docs/images/` on the slides. Speak about *why* each design choice was made, since that is what the examiner asks about.

| # | Slide | Content on the slide | What to say (key points) | Time |
|---|---|---|---|---|
| 1 | **Title** | CalcLang: A Compiler for a Calculator Language. Name, roll number, course, instructor. | One sentence: "I built a small calculator language with a hand-written scanner, parser, code generator and virtual machine, and a desktop GUI." | 0:30 |
| 2 | **Problem and goals** | The task in 5 bullets: DFA scanner, grammar, FIRST/FOLLOW, recursive-descent parser, evaluator, symbol table, GUI. Example `x = 2 ^ 3 ^ 2; print(x);` gives 512. | Explain what a compiler does, and that no `eval()`, no parser generators were used. | 1:00 |
| 3 | **Architecture** | `images/flowchart.png` and `images/architecture.png`. | Four phases (scan, parse, generate code, run on the VM); errors stop the pipeline; GUI only calls `analyze()`, so the compiler is testable on its own. | 1:00 |
| 4 | **Phase 1: tokens and DFA** | Token table (13 types), regular definitions, `images/dfa.png`. | Walk one example: `12.5` goes S0, S2, S2, S3, S4. Show `12abc` going to the error state. Mention keywords are looked up after the DFA accepts an identifier. | 1:30 |
| 5 | **Grammar problems** | Ambiguous grammar; the two parse trees for `2 + 3 * 4`; left recursion. | Ambiguity means two trees for one program. Left recursion would make recursive descent loop forever. | 1:00 |
| 6 | **Grammar transformation** | Before and after; precedence table; the 13-rule final grammar. | One non-terminal per precedence level; remove left recursion with `A -> beta A'`; left-factor `Power`. | 1:30 |
| 7 | **FIRST and FOLLOW** | The table; the LL(1) check table. | Explain one FIRST and one FOLLOW calculation. Say the sets were calculated by hand and by program and a test compares them. No conflicts, so one token of lookahead is enough. | 1:30 |
| 8 | **Recursive-descent parser** | Function-per-rule table; the code of `parse_expression` and `parse_power`; `images/tree_power.png`. | Left-assoc = loop, right-assoc = recursion. Show how the parse tree encodes precedence. | 1:30 |
| 9 | **Errors and recovery** | The error-message table; panic mode. | A missing semicolon is reported at the end of the previous token. The parser skips to the next `;` and continues, so several errors are shown. | 0:45 |
| 10 | **Code generation, VM and symbol table** | Bytecode for `x = 2 + 3 * 4;`; the stack trace table from report Section 13; symbol-table fields; runtime errors. | The generator walks the tree post-order and emits PUSH/ADD/...; the VM runs it with a stack. No `eval()`. Explicit stack avoids Python's recursion limit. Guards: division by zero, undefined variable, `9^9^9`, `(-8)^0.5`. | 1:00 |
| 11 | **Live demo** | The GUI (script below). | Show all six tabs and error handling. | 3:00 |
| 12 | **Testing, limits, conclusion** | 228 tests; 63 hand-verified end-to-end cases; mutation checks; limitations; future work. | Be honest about limitations (no comments, loops, functions). Future work: loops with an extended grammar, constant folding / optimisation. | 1:15 |

## Live demo script (3 minutes)

1. **Samples, basic.calc, F5.** Output tab shows `20`. Point to the Symbol Table tab (x, y, z).
2. **Type** `print(2 ^ 3 ^ 2); print(-2 ^ 2); print(10 - 3 - 2);` and press **F5**: `512`, `-4`, `5`. Say: "right-associative power, unary minus below power, left-associative minus."
3. **F8** (Compile & Run): open the Bytecode tab and read the instructions for the last `print`. **F6** (Tokens): show type, lexeme, line, column. **F7** (Parsing): show the tree for the power expression.
4. **Samples, errors.calc, F5.** Errors tab shows the lexical errors. **Double-click** a row to jump to the line.
5. Type `x = 10 + ;` and press **F5**: syntax error with "Expected: NUMBER, IDENTIFIER or LEFT_PAREN".
6. Type `x = 10 / 0;` and press **F5**: "Division by zero." with line and column.
7. Type `print(y);`: "Variable 'y' is not defined."
8. Optional: `x = 9 ^ 9 ^ 9;` gives an instant "too large" error and does not freeze.

**Backup plan:** keep the screenshots from `docs/images/gui_*.png` on a slide in case the laptop or projector fails.

## Questions to expect

See `docs/viva_questions.md`. Be ready to draw the DFA, write the final grammar from memory, calculate one FIRST/FOLLOW set, and trace `2 ^ 3 ^ 2` through the parser.
