# CalcLang Architecture

## 1. Pipeline

```
 source text ──► Lexer (DFA) ──► tokens ──► Parser (recursive descent) ──► AST / parse tree
                    │                              │                            │
                 LexicalError                  SyntaxError_                Evaluator ──► output
                                                                              │   ▲
                                                                        RuntimeError_  │
                                                                              ▼   │
                                                                          Symbol table
```

Each phase is a separate module and can be tested alone. The GUI only calls them and
displays what comes back; it has no compiler logic of its own.

## 2. Folder structure

```
CalcLang-Interpreter/
├── main.py                 entry point: starts the GUI
├── requirements.txt        (empty: only the standard library is used)
├── README.md
├── core/
│   ├── tokens.py           TokenType, Token, keyword table            [done, Day 1]
│   ├── errors.py           LexicalError, SyntaxError_, RuntimeError_  [done, Day 1]
│   ├── grammar.py          grammar as data + FIRST/FOLLOW/LL(1) check [done, Day 1]
│   ├── lexer.py            DFA scanner                                [done, Day 2]
│   ├── parser.py           recursive-descent parser + AST nodes       [done, Day 3]
│   ├── evaluator.py        walks the AST and computes values          [done, Day 4]
│   ├── codegen.py          AST -> stack-machine bytecode              [done, added after review]
│   ├── vm.py               virtual machine that runs the bytecode     [done, added after review]
│   └── symbol_table.py     variable storage                           [done, Day 4]
│   └── pipeline.py         runs the phases in order for the GUI       [done, Day 5]
├── gui/
│   ├── app.py              main window, buttons, tabs                 [done, Day 5]
│   ├── editor.py           code editor: line numbers, highlighting    [done, Day 5]
│   ├── panels.py           token / parse / symbol / error / output    [done, Day 5]
│   └── theme.py            colours, fonts, ttk styles                 [done, Day 5]
├── examples/               *.calc sample programs
├── tests/                  unittest files, one per module
└── docs/                   grammar, FIRST/FOLLOW, DFA, architecture, report
```

### Justified changes from the suggested layout
1. Example files use **`.calc`**, not `.ml` (`.ml` is the OCaml extension, which would
   confuse editors and the Open/Save dialogs).
2. Tests use Python's built-in **`unittest`**, so nothing needs installing
   (`python -m unittest discover tests`). `requirements.txt` stays empty on purpose.
3. The AST node classes live inside `parser.py` (they are small dataclasses).
   If they grow, they move to `core/ast_nodes.py`.

## 3. Module contracts (what each module takes and returns)

| Module | Public API | Returns / raises |
|---|---|---|
| lexer | `Lexer(source).scan()` | `(tokens: list[Token], errors: list[LexicalError])` |
| parser | `p = Parser(tokens); p.parse_program()` then read `p.errors` | `Program` AST; syntax errors are **collected** in `p.errors` (panic-mode recovery at `;`), not raised. `format_tree(node)` returns the tree as text. If `p.errors` is non-empty the program must not be evaluated. |
| symbol_table | `SymbolTable.define/lookup/update/all()` | entries (name, value, type, line); lookup raises `RuntimeError_` if undefined |
| evaluator | `output, errors = Evaluator(symbols).run(program)` | printed lines + list with 0 or 1 `RuntimeError_`. Stops at the first runtime error but keeps the lines printed before it. `format_number(v)` formats values for display. |
| grammar | `compute_first()`, `compute_follow()`, `check_ll1()` | sets / conflict list |

The GUI's "Run" button calls them in order and stops at the first phase that reports errors.
"Scan Tokens" runs only the lexer; "Parse Program" runs lexer + parser.

## 4. Error handling policy

- Lexer collects **all** lexical errors in one pass (skips the bad lexeme and continues).
- Parser reports the first syntax error with line, column and an `Expected:` list built from FIRST/FOLLOW.
- Evaluator stops at the first runtime error.
- Every phase is wrapped so that the GUI shows an error in the Errors tab and never crashes.

Error message formats (from the assignment):

```
Lexical Error: Invalid character: @  Line: 2  Column: 5
Syntax Error: Expected NUMBER, IDENTIFIER or LEFT_PAREN  Line: 1
Runtime Error: Division by zero.  Line: 1
Runtime Error: Variable 'y' is not defined.  Line: 1
```

## 5. AST design (implemented in `parser.py`)

Nesting limit: parentheses / unary signs / `^` chains may nest 100 levels (`MAX_NESTING`).
Deeper input gives a normal syntax error instead of a Python `RecursionError`.
Note for Day 4: a flat chain like `1+1+1+...` makes a *deep* left-leaning tree, so the
evaluator must not rely on plain recursion for that case.

```
Program(statements)
Assign(name, expr, line)        Print(expr, line)
Binary(op, left, right, line)   Unary(op, operand, line)
Number(value)                   Variable(name, line)
```

`Evaluator` visits each node type. Precedence and associativity are already
baked into the tree shape, so the evaluator never needs to think about them.

## 5b. Evaluator and symbol table (implemented)

- **No `eval()`.** The evaluator does a post-order walk of the AST (children first, then the operator),
  using an explicit stack so long expressions like `1+1+...+1` cannot hit Python's recursion limit.
- **Numbers:** `int` and `float`. `10 / 5` gives the int `5`; `10 / 4` gives the float `2.5`.
  Display: whole floats print without `.0`, other floats use 12 significant digits (`0.1 + 0.2` shows `0.3`).
- **Runtime errors** (all carry line and column): division by zero (also `0 ^ -1`), undefined variable,
  negative number to a fractional power (Python would silently produce a complex number), and
  "too large" when a number passes 4000 bits (so `9 ^ 9 ^ 9` fails instantly instead of freezing).
- **Symbol table:** dictionary of `Symbol(name, value, type_name, line)`; `insert`, `update`, `assign`
  (insert-or-update), `lookup` (raises the undefined-variable error), `entries()` for the GUI.
- A failed assignment (e.g. `x = x + 1;` with no `x`) stores nothing.

## 5c. Pipeline and GUI (implemented)

- `core/pipeline.py`: `analyze(source, stage)` with stage `"scan"`, `"parse"` or `"run"` runs the phases in
  order and returns one `PipelineResult` (tokens, errors per phase, tree text, output, symbols, status
  message). Lexical errors stop before parsing, syntax errors stop before evaluation. The GUI calls only this,
  so all compiler behaviour is testable without a window.
- `gui/app.py` builds the window (header with status, toolbar, editor / output split, status bar). Every
  action resets all tabs first, so results from an earlier run never stay on screen.
- `gui/editor.py` highlights code with the real scanner (`Lexer`), so the colours show what phase 1 recognises.
- Never crashes: the pipeline call is wrapped, and Tk's `report_callback_exception` is overridden, so an
  unexpected failure appears as an "Internal Error" row in the Errors tab and the app keeps working.
- Window size is scaled by the display-scaling factor and limited to the screen size.

Design choice: the *parse tree* shown in the Parsing tab is the abstract syntax tree (operators as nodes).
The full derivation with every non-terminal is in `docs/grammar.md` section 8.

## 6. Seven-day plan

| Day | Goal | Status |
|---|---|---|
| 1 | Grammar, tokens, DFA design, structure, FIRST/FOLLOW | **Done** |
| 2 | `lexer.py` + `tests/test_lexer.py` | **Done** |
| 3 | `parser.py` + parse-tree output + tests | **Done** |
| 4 | `evaluator.py`, `symbol_table.py` + tests | **Done** |
| 5 | Tkinter GUI | **Done** (checked on screen under a virtual display; Windows run still to do) |
| 6 | Integration testing (63 end-to-end cases, mutation checks) | **Done** on Linux; the Windows run is for the student |
| 7 | Report, user guide, viva questions, presentation | **Done** (title page and Windows result to fill in) |
| + | Code generator, virtual machine, Bytecode tab (so the project is a compiler, not only an interpreter) | **Done** |
