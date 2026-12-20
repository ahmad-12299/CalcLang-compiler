# CalcLang Compiler

A hand-written **DFA scanner**, **recursive-descent parser**, **code generator** and
**virtual machine** (plus a direct **evaluator**) for a small calculator language, with a dark-theme **Tkinter** desktop GUI.
CS-415 Compiler Construction project. Python 3.11+ and the standard library only.

```
x = 10; y = 5; z = x + y * 2; print(z);     ->  20
x = 2 ^ 3 ^ 2; print(x);                    ->  512   (^ is right-associative)
```

## Run it

```
python main.py
```

Windows: install Python 3.11+ from python.org (tick "tcl/tk" in the installer, it is on by
default), then run the command above in the project folder. No `pip install` is needed.

## Using the application

| Button / key | What it does |
|---|---|
| **Run / Interpret** (F5, Ctrl+Enter) | Interpreter path: scan, parse and evaluate the tree directly. Shows the Output tab (or the Errors tab) |
| **Compile & Run** (F8) | Compiler path: scan, parse, generate bytecode, run it on the virtual machine. Shows the Bytecode tab (or the Errors tab) |
| **Scan Tokens** (F6) | Phase 1 only: lists every token with type, lexeme, line, column |
| **Parse Program** (F7) | Phases 1-2: checks the grammar and shows the parse tree |
| **Clear Editor** | Empties the editor and all tabs |
| **Open File** (Ctrl+O) / **Save File** (Ctrl+S) | Load / save `.calc` programs |
| **Samples** | Loads a program from `examples/` |

Tabs: **Tokens**, **Parsing** (status + parse tree), **Bytecode** (generated stack-machine code), **Symbol Table** (variable, value, type,
line), **Errors** (double-click a row to jump to that line), **Output**.

Lexical errors stop the run before parsing, and syntax errors stop it before code generation or evaluation
(like a real compiler). Lines containing errors are highlighted in the editor.

### The language

- Statements end with `;`:  `name = expression;`  and  `print(expression);`
- Operators, high to low precedence: `( )`, `^` (right-assoc), unary `+ -`, `* /` (left-assoc), `+ -` (left-assoc)
- Numbers: `10`, `3.14`. Names: letters, digits, `_` (not starting with a digit). `print` is the only keyword.
- `-2 ^ 2` is `-4` (like in mathematics). `2 ^ -1` is `0.5`.

## Project layout

```
main.py             start the GUI
core/               the compiler (no GUI code)
  tokens.py           token types
  errors.py           error classes
  lexer.py            DFA scanner
  grammar.py          grammar + FIRST/FOLLOW/LL(1) computation
  parser.py           recursive-descent parser, AST, tree printer
  codegen.py          code generator: AST -> stack-machine instructions (bytecode)
  vm.py               virtual machine that runs the bytecode
  evaluator.py        direct expression evaluator (no eval()); its arithmetic is shared with the VM
  symbol_table.py     variable storage
  pipeline.py         runs the phases in order for the GUI
gui/                the Tkinter application
  app.py              main window and buttons
  editor.py           editor, line numbers, syntax highlighting
  panels.py           the six output tabs
  theme.py            colours, fonts, styles
examples/           sample programs (errors.calc contains deliberate mistakes)
tests/              unit tests
docs/               design notes, report, user guide, viva questions, slides outline
  project_report.md   the report (source); CalcLang_Project_Report.docx is built from it
  test_cases.md       the 63 end-to-end cases with real results (generated)
  user_guide.md, presentation_outline.md, viva_questions.md
  images/             diagrams and screenshots used by the report
tools/              scripts that generate the docs from the real code
  make_test_table.py    writes docs/test_cases.md
  make_diagrams.py      DFA, flowchart, architecture, parse trees (needs Graphviz)
  make_screenshots.py   GUI screenshots (needs a display)
  build_report_docx.py  builds the Word report (needs pandoc + python-docx)
```

Rebuild the Word report after editing `docs/project_report.md`:
`python tools/build_report_docx.py`

## Tests

```
python -m unittest discover tests
```

Runs 228 tests. The 36 GUI tests need Tkinter and a display; on a normal Windows
install they run with the rest. Where Tkinter or a display is missing they are skipped
automatically. (Headless Linux: `xvfb-run -a python -m unittest discover tests`.)

Useful command-line demos: `python -m core.lexer FILE`, `python -m core.parser FILE`,
`python -m core.evaluator FILE`, `python -m core.grammar`.

## Status

- [x] Day 1: grammar, tokens, DFA design, FIRST/FOLLOW, structure (see `docs/`)
- [x] Day 2: scanner
- [x] Day 3: parser
- [x] Day 4: evaluator and symbol table
- [x] Day 5: Tkinter GUI
- [x] Day 6-7: integration tests, report, user guide, viva questions, presentation outline
- [x] Added after review: code generator + virtual machine (the compiler's last phase), Bytecode tab, Compile & Run button
- [ ] Still yours: run `python main.py` on Windows, fill in the placeholders in `docs/project_report.md`
