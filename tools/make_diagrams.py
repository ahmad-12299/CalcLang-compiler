"""Draws the report diagrams into docs/images/ using Graphviz ('dot').

    python tools/make_diagrams.py

* dfa.png       is generated from the scanner's REAL transition table (core/lexer.py)
* tree_*.png    are generated from the REAL parser's output (core/parser.py)
* flowchart.png and architecture.png show the system structure
"""
import os
import subprocess
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.lexer import ACCEPTING_STATES, TRANSITIONS, CharClass, Lexer, State  # noqa: E402
from core.parser import Binary, Parser, Unary, _label_and_children  # noqa: E402

OUT = os.path.join(ROOT, "docs", "images")
FONT = "Helvetica"


def render(name: str, dot_source: str) -> None:
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    subprocess.run(["dot", "-Tpng", "-Gdpi=170", "-o", path], input=dot_source.encode(), check=True)
    print("wrote", os.path.relpath(path, ROOT))


# ------------------------------------------------------------------ DFA diagram
CLASS_LABEL = {
    CharClass.LETTER: "letter or _",
    CharClass.DIGIT: "digit",
    CharClass.DOT: "'.' (decimal point)",
    CharClass.OPERATOR: "+ - * / ^ = ( ) ;",
    CharClass.WHITESPACE: "whitespace",
    CharClass.OTHER: "other character",
    CharClass.EOF: "end of input",
}
STATE_LABEL = {
    State.START: "S0\\nSTART",
    State.IN_IDENTIFIER: "S1\\nIN_IDENTIFIER",
    State.IN_INTEGER: "S2\\nIN_INTEGER",
    State.AFTER_DOT: "S3\\nAFTER_DOT",
    State.IN_FRACTION: "S4\\nIN_FRACTION",
    State.OPERATOR: "S5\\nOPERATOR",
    State.ERROR: "ERR\\nERROR",
}
ACCEPT_NOTE = {
    State.IN_IDENTIFIER: "accepts IDENTIFIER\\n(or PRINT)",
    State.IN_INTEGER: "accepts NUMBER",
    State.IN_FRACTION: "accepts NUMBER",
    State.OPERATOR: "accepts the operator\\nor delimiter token",
}


def dfa_diagram(rankdir: str = "LR") -> str:
    """Graphviz source for the DFA, built from the scanner's real TRANSITIONS table.
    rankdir "LR" = wide (slides), "TB" = tall (portrait report pages)."""
    edges: dict[tuple[State, State], list[str]] = defaultdict(list)
    for (src, cls), dst in TRANSITIONS.items():
        edges[(src, dst)].append(CLASS_LABEL[cls])
    edges[(State.START, State.START)].append("whitespace (skipped)")

    out = ["digraph DFA {", f"  rankdir={rankdir};",
           f'  graph [fontname="{FONT}", pad=0.3, nodesep=0.6, ranksep=0.9];',
           f'  node [fontname="{FONT}", fontsize=12, style=filled, fillcolor="#f4f6fb", color="#3b4a7a"];',
           f'  edge [fontname="{FONT}", fontsize=11, color="#3b4a7a"];',
           "  __start [shape=point, width=0.1, label=\"\"];",
           '  legend [shape=note, fontsize=10, fillcolor="#fffbe6", color="#b08900", '
           'label="Green notes: accepting states. From an accepting state, any character with\\n'
           'no arrow ends the token: it is emitted and that character is NOT consumed (back up).\\n'
           'Red arrows: the lexeme is malformed or the character is invalid."];',
           f"  __start -> {State.START.name};"]
    for state in State:
        shape = "doublecircle" if state in ACCEPTING_STATES else "circle"
        extra = ', fillcolor="#fde8ea", color="#b3263a"' if state is State.ERROR else ""
        out.append(f'  {state.name} [shape={shape}, label="{STATE_LABEL[state]}"{extra}];')
        if state in ACCEPT_NOTE:
            out.append(f'  note_{state.name} [shape=note, fontsize=10, fillcolor="#e8f5e9", '
                       f'color="#2e7d32", label="{ACCEPT_NOTE[state]}"];')
            out.append(f'  {state.name} -> note_{state.name} [style=dotted, arrowhead=none, color="#2e7d32"];')
    for (src, dst), labels in sorted(edges.items(), key=lambda kv: (kv[0][0].value, kv[0][1].value)):
        text = "\\n".join(labels)
        colour = ', color="#b3263a", fontcolor="#b3263a"' if dst is State.ERROR else ""
        out.append(f'  {src.name} -> {dst.name} [label="{text}"{colour}];')
    out.append("}")
    return "\n".join(out)


# ------------------------------------------------------------------ parse trees (from the real parser)
def tree_diagram(source: str) -> str:
    tokens, errors = Lexer(source).scan()
    assert not errors, errors
    parser = Parser(tokens)
    program = parser.parse_program()
    assert not parser.errors, parser.errors
    node = program.statements[0].expr if len(program.statements) == 1 else program

    lines = ["digraph T {", "  rankdir=TB;",
             f'  graph [fontname="{FONT}", pad=0.3, nodesep=0.4, ranksep=0.5];',
             f'  node [fontname="{FONT}", fontsize=13, style="rounded,filled", shape=box];',
             f'  edge [color="#3b4a7a", arrowhead=none];']
    stack = [(node, None)]
    counter = 0
    while stack:
        n, parent = stack.pop()
        counter += 1
        me = f"n{counter}"
        label, children = _label_and_children(n)
        if isinstance(n, (Binary, Unary)):
            fill = "#dbe7ff"
        elif children:
            fill = "#e8e8f5"
        else:
            fill = "#fff1d6"
        lines.append(f'  {me} [label="{label}", fillcolor="{fill}", color="#3b4a7a"];')
        if parent:
            lines.append(f"  {parent} -> {me};")
        for child in reversed(children):
            stack.append((child, me))
    lines.append("}")
    return "\n".join(lines)


# ------------------------------------------------------------------ system diagrams
FLOWCHART = f'''digraph Flow {{
  rankdir=TB;
  graph [fontname="{FONT}", pad=0.3, nodesep=0.5, ranksep=0.5];
  node [fontname="{FONT}", fontsize=12, style="rounded,filled", shape=box, fillcolor="#f4f6fb", color="#3b4a7a"];
  edge [fontname="{FONT}", fontsize=10, color="#3b4a7a"];

  src   [label="CalcLang source code\\n(editor / file)", fillcolor="#fff1d6"];
  lex   [label="Phase 1: Lexical analysis\\nDFA scanner (core/lexer.py)"];
  tok   [label="Token list\\n(type, lexeme, line, column)", shape=parallelogram, fillcolor="#e8f5e9"];
  lexq  [label="Lexical\\nerrors?", shape=diamond, fillcolor="#ffffff"];
  par   [label="Phase 2: Syntax analysis\\nrecursive-descent parser (core/parser.py)"];
  ast   [label="Parse tree / AST", shape=parallelogram, fillcolor="#e8f5e9"];
  synq  [label="Syntax\\nerrors?", shape=diamond, fillcolor="#ffffff"];
  cg    [label="Phase 3: Code generation\\n(core/codegen.py)"];
  bc    [label="Bytecode\\n(stack-machine instructions)", shape=parallelogram, fillcolor="#e8f5e9"];
  vm    [label="Phase 4: Virtual machine\\n(core/vm.py)"];
  ev    [label="Direct evaluation\\n(core/evaluator.py)\\nRun / Interpret button", fillcolor="#eeeeee", style="rounded,filled,dashed"];
  sym   [label="Symbol table\\n(core/symbol_table.py)", shape=cylinder, fillcolor="#e8f5e9"];
  runq  [label="Runtime\\nerror?", shape=diamond, fillcolor="#ffffff"];
  out   [label="Output tab\\n(printed results)", fillcolor="#e8f5e9"];
  err   [label="Errors tab\\n(type, line, column, message)", fillcolor="#fde8ea", color="#b3263a"];

  src -> lex -> tok -> lexq;
  lexq -> err [label="yes: stop", color="#b3263a", fontcolor="#b3263a"];
  lexq -> par [label="no"];
  par -> ast -> synq;
  synq -> err [label="yes: stop", color="#b3263a", fontcolor="#b3263a"];
  synq -> cg [label="no"];
  synq -> ev [label="no", style=dashed];
  cg -> bc -> vm;
  vm -> sym [dir=both, label="store / look up"];
  vm -> runq;
  ev -> runq [style=dashed];
  runq -> err [label="yes: stop", color="#b3263a", fontcolor="#b3263a"];
  runq -> out [label="no"];
}}'''

ARCHITECTURE = f'''digraph Arch {{
  rankdir=TB;
  graph [fontname="{FONT}", pad=0.3, nodesep=0.35, ranksep=0.7, compound=true];
  node [fontname="{FONT}", fontsize=12, style="rounded,filled", shape=box, fillcolor="#f4f6fb", color="#3b4a7a"];
  edge [color="#3b4a7a", fontname="{FONT}", fontsize=10];

  subgraph cluster_gui {{
    label="gui/  (Tkinter application)"; fontname="{FONT}"; style="rounded"; color="#7a8ac0";
    app [label="app.py\\nwindow, buttons, tabs"];
    editor [label="editor.py\\neditor, line numbers,\\nhighlighting"];
    panels [label="panels.py\\nTokens / Parsing / Bytecode /\\nSymbols / Errors / Output"];
    theme [label="theme.py\\ncolours, fonts"];
  }}
  pipe [label="core/pipeline.py\\nanalyze(source, stage)", fillcolor="#dbe7ff"];
  subgraph cluster_core {{
    label="core/  (the compiler, no GUI code)"; fontname="{FONT}"; style="rounded"; color="#7a8ac0";
    lexer [label="lexer.py\\nDFA scanner"];
    parser [label="parser.py\\nrecursive descent + AST"];
    codegen [label="codegen.py\\nAST to bytecode"];
    vm [label="vm.py\\nstack machine"];
    evaluator [label="evaluator.py\\n(direct evaluation)"];
    symbols [label="symbol_table.py"];
    tokens [label="tokens.py", fillcolor="#e8f5e9"];
    errors [label="errors.py", fillcolor="#e8f5e9"];
    grammar [label="grammar.py\\nFIRST / FOLLOW / LL(1) check", fillcolor="#fff1d6"];
  }}
  main [label="main.py", fillcolor="#fff1d6"];
  main -> app;
  app -> editor; app -> panels; app -> theme;
  app -> pipe;
  editor -> lexer [label="highlighting", style=dashed];
  pipe -> lexer; pipe -> parser; pipe -> codegen; pipe -> vm; pipe -> evaluator;
  vm -> evaluator [style=dashed, label="same arithmetic"];
  vm -> symbols; evaluator -> symbols;
  lexer -> tokens; parser -> tokens; parser -> errors; lexer -> errors; evaluator -> errors; vm -> errors;
  grammar -> parser [style=dashed, label="documents / verifies", constraint=false];
}}'''


def main() -> None:
    render("dfa.png", dfa_diagram("LR"))
    render("dfa_portrait.png", dfa_diagram("TB"))
    render("flowchart.png", FLOWCHART)
    render("architecture.png", ARCHITECTURE)
    for name, src in [("tree_precedence.png", "x = 2 + 3 * 4;"),
                      ("tree_power.png", "x = 2 ^ 3 ^ 2;"),
                      ("tree_parentheses.png", "a = (10 + 5) * 2;"),
                      ("tree_unary.png", "x = -2 ^ 2;"),
                      ("tree_left_assoc.png", "x = 10 - 3 - 2;")]:
        render(name, tree_diagram(src))


if __name__ == "__main__":
    main()
