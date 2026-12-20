"""The output tabs: Tokens, Parsing, Bytecode, Symbol Table, Errors, Output.

Each panel has a small `set_...()` method that replaces its content and a `clear()`
method that returns it to the "nothing here yet" state. Panels only DISPLAY data;
all compiler work happens in core/.
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable

from core.evaluator import format_number
from core.tokens import Token, TokenType as T
from gui import theme

# Row colours per token category in the Tokens table.
_TOKEN_TAGS = {
    T.PRINT: "kw", T.NUMBER: "num", T.IDENTIFIER: "ident", T.EOF: "eof",
    T.PLUS: "op", T.MINUS: "op", T.MULTIPLY: "op", T.DIVIDE: "op", T.POWER: "op", T.ASSIGN: "op",
    T.LEFT_PAREN: "punct", T.RIGHT_PAREN: "punct", T.SEMICOLON: "punct",
}


def _make_table(parent, columns) -> ttk.Treeview:
    """Build a Treeview inside `parent` with a vertical scrollbar.
    `columns` is a list of (id, heading, width, anchor, stretch)."""
    tree = ttk.Treeview(parent, columns=[c[0] for c in columns], show="headings",
                        selectmode="browse")
    for col_id, heading, width, anchor, stretch in columns:
        tree.heading(col_id, text=heading, anchor=anchor)
        tree.column(col_id, width=width, minwidth=40, anchor=anchor, stretch=stretch)
    scroll = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.grid(row=1, column=0, sticky="nsew")
    scroll.grid(row=1, column=1, sticky="ns")
    # Zebra stripes make wide rows easier to read.
    tree.tag_configure("odd", background=theme.EDITOR_BG)
    tree.tag_configure("even", background="#1e2030")
    return tree


class _TablePanel(ttk.Frame):
    """Base class: a hint line on top and a table below."""

    def __init__(self, parent, columns, empty_hint: str):
        super().__init__(parent)
        self._empty_hint = empty_hint
        self.hint = ttk.Label(self, text=empty_hint, style="Hint.TLabel")
        self.hint.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.tree = _make_table(self, columns)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

    def _clear_rows(self) -> None:
        self.tree.delete(*self.tree.get_children())

    def _add_row(self, values, extra_tag=None) -> None:
        stripe = "even" if len(self.tree.get_children()) % 2 else "odd"
        tags = (stripe, extra_tag) if extra_tag else (stripe,)
        self.tree.insert("", "end", values=values, tags=tags)

    def clear(self) -> None:
        self._clear_rows()
        self.hint.configure(text=self._empty_hint)


class TokensPanel(_TablePanel):
    def __init__(self, parent):
        super().__init__(parent, [
            ("no", "#", 60, "e", False),
            ("type", "Token type", 170, "w", False),
            ("lexeme", "Lexeme", 200, "w", True),
            ("line", "Line", 80, "e", False),
            ("column", "Column", 80, "e", False),
        ], "No tokens yet. Click Scan Tokens.")
        self.tree.tag_configure("kw", foreground=theme.SYN_KEYWORD)
        self.tree.tag_configure("num", foreground=theme.SYN_NUMBER)
        self.tree.tag_configure("op", foreground=theme.SYN_OPERATOR)
        self.tree.tag_configure("punct", foreground=theme.SYN_PUNCT)
        self.tree.tag_configure("eof", foreground=theme.MUTED)

    def set_tokens(self, tokens: list[Token]) -> None:
        self._clear_rows()
        for number, token in enumerate(tokens, start=1):
            lexeme = "(end of input)" if token.type is T.EOF else token.lexeme
            self._add_row((number, token.type.name, lexeme, token.line, token.column),
                          _TOKEN_TAGS.get(token.type))
        real = max(len(tokens) - 1, 0)
        self.hint.configure(text=f"{real} token{'' if real == 1 else 's'} (plus the EOF marker)")


class ParsingPanel(ttk.Frame):
    """Status line + the parse tree as text."""

    def __init__(self, parent, fonts):
        super().__init__(parent)
        self.status = ttk.Label(self, text="", style="Hint.TLabel")
        self.status.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.text = tk.Text(self, wrap="none", font=fonts["code"], bg=theme.EDITOR_BG, fg=theme.FG,
                            relief="flat", borderwidth=0, highlightthickness=0, padx=14, pady=10,
                            state="disabled", cursor="arrow", selectbackground=theme.SELECTION)
        y = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        x = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        self.text.grid(row=1, column=0, sticky="nsew")
        y.grid(row=1, column=1, sticky="ns")
        x.grid(row=2, column=0, sticky="ew")
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        self.clear()

    def _show(self, message: str, colour: str, body: str) -> None:
        self.status.configure(text=message, foreground=colour)
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", body)
        self.text.configure(state="disabled")

    def clear(self) -> None:
        self._show("Not parsed yet. Click Parse Program.", theme.MUTED, "")

    def set_result(self, message: str, ok: bool, tree_text: str) -> None:
        self._show(message, theme.OK if ok else theme.ERROR, tree_text)

    def set_skipped(self, message: str) -> None:
        self._show(message, theme.WARN, "")


class BytecodePanel(ParsingPanel):
    """Status line + the generated stack-machine code as text."""

    def clear(self) -> None:
        self._show("No code generated yet. Click Compile & Run.", theme.MUTED, "")


class SymbolTablePanel(_TablePanel):
    def __init__(self, parent):
        super().__init__(parent, [
            ("name", "Variable", 220, "w", False),
            ("value", "Value", 220, "w", True),
            ("type", "Type", 110, "w", False),
            ("line", "Line assigned", 130, "e", False),
        ], "No variables yet. Click Run / Interpret.")

    def set_symbols(self, symbols) -> None:
        self._clear_rows()
        for s in symbols:
            self._add_row((s.name, format_number(s.value), s.type_name, s.line))
        n = len(symbols)
        self.hint.configure(text=f"{n} variable{'' if n == 1 else 's'}" if n
                            else "The program assigned no variables.")


class ErrorsPanel(_TablePanel):
    def __init__(self, parent, on_select: Callable[[int | None, int | None], None]):
        super().__init__(parent, [
            ("kind", "Type", 160, "w", False),
            ("line", "Line", 80, "center", False),
            ("column", "Column", 90, "center", False),
            ("message", "Message", 600, "w", True),
        ], "No errors.")
        self._on_select = on_select
        self._positions: dict[str, tuple[int | None, int | None]] = {}
        self.tree.tag_configure("error", foreground=theme.ERROR)
        self.tree.bind("<Double-1>", self._double_clicked)
        self.tree.bind("<Return>", self._double_clicked)

    def set_errors(self, errors) -> None:
        self._clear_rows()
        self._positions.clear()
        for e in errors:
            line = e.line if e.line is not None else "-"
            column = e.column if e.column is not None else "-"
            self._add_row((e.kind, line, column, e.message), "error")
            self._positions[self.tree.get_children()[-1]] = (e.line, e.column)
        n = len(errors)
        self.hint.configure(
            text=(f"{n} error{'' if n == 1 else 's'}. Double-click a row to jump to it in the editor."
                  if n else "No errors."),
            foreground=theme.ERROR if n else theme.MUTED)

    def clear(self) -> None:
        super().clear()
        self._positions.clear()
        self.hint.configure(foreground=theme.MUTED)

    def _double_clicked(self, _event) -> None:
        selected = self.tree.selection()
        if selected:
            line, column = self._positions.get(selected[0], (None, None))
            self._on_select(line, column)


class OutputPanel(ttk.Frame):
    """The program's printed results, in a terminal-like view."""

    def __init__(self, parent, fonts):
        super().__init__(parent)
        self.hint = ttk.Label(self, text="", style="Hint.TLabel")
        self.hint.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.text = tk.Text(self, wrap="word", font=fonts["code"], bg=theme.EDITOR_BG, fg=theme.OK,
                            relief="flat", borderwidth=0, highlightthickness=0, padx=14, pady=10,
                            state="disabled", cursor="arrow", selectbackground=theme.SELECTION)
        y = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=y.set)
        self.text.grid(row=1, column=0, sticky="nsew")
        y.grid(row=1, column=1, sticky="ns")
        self.text.tag_configure("note", foreground=theme.ERROR)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        self.clear()

    def _show(self, hint: str, hint_colour: str, lines: list[str], note: str = "") -> None:
        self.hint.configure(text=hint, foreground=hint_colour)
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for line in lines:
            self.text.insert("end", line + "\n")
        if note:
            self.text.insert("end", note + "\n", "note")
        self.text.configure(state="disabled")

    def clear(self) -> None:
        self._show("No output yet. Click Run / Interpret.", theme.MUTED, [])

    def set_output(self, lines: list[str], stopped_by_error: bool) -> None:
        if stopped_by_error:
            self._show("Execution stopped by an error.", theme.ERROR, lines,
                       "Execution stopped. See the Errors tab.")
        elif lines:
            self._show(f"{len(lines)} line{'' if len(lines) == 1 else 's'} of output",
                       theme.MUTED, lines)
        else:
            self._show("The program ran but printed nothing.", theme.MUTED, [])

    def set_skipped(self, message: str) -> None:
        self._show(message, theme.WARN, [])
