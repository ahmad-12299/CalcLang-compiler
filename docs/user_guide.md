# CalcLang Compiler: User Guide

## 1. Installing and starting

1. Install **Python 3.11 or newer** from python.org. On Windows, keep the *tcl/tk and IDLE* option ticked in the installer (it is on by default); the program needs it for its window.
2. Unzip the project folder anywhere.
3. Open a terminal (Command Prompt or PowerShell) **in the project folder** and run:

```
python main.py
```

(If `python` is not recognised on Windows, try `py main.py`.) No packages need to be installed.

**Problems?**

| Message | Fix |
|---|---|
| `No module named 'tkinter'` | Windows: re-run the Python installer, choose *Modify* and tick *tcl/tk and IDLE*. Linux: `sudo apt install python3-tk`. |
| `needs Python 3.11 or newer` | Install a newer Python. |
| Text looks blurry on a high-resolution screen | Already handled on Windows (the app declares itself DPI-aware). Restart the app after changing display scaling. |

## 2. The window

| Area | What it does |
|---|---|
| **Header** | Application name and a coloured status message: green = success, red = errors found, grey = ready. |
| **Toolbar** | The buttons described in section 3. |
| **Source Code** | The editor. Shows line numbers, colours the code, and shows which file you are working on (top right). |
| **Output tabs** | Tokens, Parsing, Bytecode, Symbol Table, Errors, Output (section 4). Drag the divider between the editor and the tabs to resize. |
| **Status bar** | Cursor position (line, column) and keyboard shortcuts. |

Editor colours: **print** is purple and bold, numbers are orange, operators are cyan, brackets and semicolons are grey-blue, and characters the scanner rejects are underlined in red. A line that contains an error has a red background after you run.

## 3. Buttons and shortcuts

| Button | Shortcut | What happens |
|---|---|---|
| **Run / Interpret** | F5 or Ctrl+Enter | Interpreter path: scans, parses and evaluates the tree directly. Shows the Output tab, or the Errors tab if something is wrong. |
| **Compile & Run** | F8 | Compiler path: scans, parses, generates bytecode and runs it on the virtual machine. Shows the Bytecode tab, or the Errors tab if something is wrong. The result is the same as Run / Interpret. |
| **Scan Tokens** | F6 | Phase 1 only. Shows the token table. |
| **Parse Program** | F7 | Phases 1 and 2. Checks the grammar and shows the parse tree. Nothing is executed. |
| **Clear Editor** | | Empties the editor and every tab. |
| **Open File** | Ctrl+O | Loads a `.calc` or `.txt` file. |
| **Save File** | Ctrl+S | Saves to the current file, or asks for a name the first time. |
| **Samples** | | Loads one of the example programs. `errors.calc` contains deliberate mistakes. |

Every button press clears the old results first, so what you see always belongs to the latest action.

## 4. The six tabs

| Tab | Content |
|---|---|
| **Tokens** | One row per token: number, type, lexeme, line, column. The last row is `EOF`, the end-of-input marker. |
| **Parsing** | A status line and the parse tree. Operators are the nodes; a deeper node is calculated first. |
| **Bytecode** | Filled by *Compile & Run*. The instructions generated for the stack machine, one per row, with the source line and column each came from (for example `PUSH 2`, `MUL`, `STORE x`). |
| **Symbol Table** | Every variable with its value, type (`int` or `float`) and the line where it was last assigned. |
| **Errors** | Lexical, syntax and runtime errors with line and column. **Double-click a row** to jump to that spot in the editor. The tab title shows the count, for example *Errors (2)*. |
| **Output** | What the program printed with `print(...)`. |

## 5. Writing CalcLang

```
x = 10;                 # a statement ends with ;
y = 5;
z = x + y * 2;          # * is done before +
print(z);               # prints 20
print((x + y) * 2);     # parentheses first: 30
print(2 ^ 3 ^ 2);       # ^ goes right to left: 2^(3^2) = 512
print(-2 ^ 2);          # -4 : the minus applies after the power
print(7 / 2);           # 3.5
```

*(The `#` comments above are only for this guide. CalcLang has no comments; typing `#` in a program is a lexical error.)*

**Rules**

- Two kinds of statement: `name = expression;` and `print(expression);`. Both end with a semicolon.
- Operators from strongest to weakest: `( )`, then `^` (right to left), then a unary `+` or `-`, then `*` and `/` (left to right), then `+` and `-` (left to right).
- Numbers: `10`, `3.14`. Write `0.5`, not `.5`. Scientific notation (`1e5`) is not supported.
- Names: start with a letter or `_`, then letters, digits, `_`. Names are case-sensitive (`a` and `A` are different).
- `print` is the only reserved word.
- A variable must be assigned before it is used.
- Spaces and new lines are free: put several statements on one line or spread one over many.
- Results: whole numbers stay exact (`2 ^ 64` is printed in full). `10 / 5` gives `5`, `10 / 4` gives `2.5`, and decimals are shown with up to 12 significant digits.

## 6. Understanding error messages

| Message | Meaning and fix |
|---|---|
| `Lexical Error: Invalid character: @  Line: 2  Column: 5` | A character that is not part of CalcLang. Delete it. |
| `Lexical Error: Malformed numeric literal: 12abc` | A number glued to letters, or `3.`, or `1.2.3`. Fix the number. |
| `Syntax Error: Unexpected SEMICOLON ';'. Expected: NUMBER, IDENTIFIER or LEFT_PAREN` | An operand is missing, for example `x = 10 + ;`. |
| `Syntax Error: Missing semicolon. Expected: SEMICOLON, found ...` | Add `;` at the reported position (the end of the previous token). |
| `Syntax Error: Missing closing parenthesis. Expected: RIGHT_PAREN ...` | A `(` was never closed. |
| `Runtime Error: Division by zero.` | The right side of `/` is zero (also `0 ^ -1`). |
| `Runtime Error: Variable 'y' is not defined.` | `y` was used before it was assigned. |
| `Runtime Error: Result is too large to calculate.` | The number would exceed about 1,200 digits, for example `9 ^ 9 ^ 9`. |
| `Runtime Error: Cannot raise a negative number to a fractional power.` | For example `(-8) ^ 0.5`. |

**Order of checking.** Lexical errors are reported first and stop everything after them. Fix them, and any syntax errors appear next. Only a program with no lexical and syntax errors is executed. If a runtime error stops a program, the lines printed before it are still shown in the Output tab, and the Symbol Table shows the variables assigned so far.

## 7. Example session

1. Click **Samples** and choose `variables.calc`.
2. Press **F6**: the Tokens tab lists every token with its position.
3. Press **F7**: the Parsing tab shows the tree.
4. Press **F5**: the Output tab shows `50` and `11`; the Symbol Table tab shows `a`, `b`, `c`.
5. Change `b = 20;` to `b = 20 @;` and press **F5** again: the Errors tab shows the invalid character, and double-clicking the row jumps to line 2.
