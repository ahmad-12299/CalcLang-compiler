"""Source-code editor: monospace text area + line numbers + syntax highlighting.

The highlighting uses the project's REAL scanner (core/lexer.py), so what you see
coloured is exactly what the compiler's first phase recognises.
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable

from core.lexer import Lexer
from core.tokens import TokenType as T
from gui import theme

_TAB_AS_SPACES = "    "

# Which highlight tag each token type gets.
_TAG_FOR_TOKEN = {
    T.PRINT: "kw",
    T.NUMBER: "num",
    T.IDENTIFIER: "ident",
    T.PLUS: "op", T.MINUS: "op", T.MULTIPLY: "op", T.DIVIDE: "op", T.POWER: "op", T.ASSIGN: "op",
    T.LEFT_PAREN: "punct", T.RIGHT_PAREN: "punct", T.SEMICOLON: "punct",
}


class CodeText(tk.Text):
    """A Text widget that fires the virtual event <<Change>> whenever its content,
    cursor or scroll position changes (plain Tk has no such event; this is the
    standard 'proxy' trick: we intercept every Tcl command sent to the widget)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._orig_command = self._w + "_orig"
        self.tk.call("rename", self._w, self._orig_command)
        self.tk.createcommand(self._w, self._proxy)

    def _proxy(self, *args):
        result = self.tk.call((self._orig_command,) + args)
        changed = (
            args[0] in ("insert", "replace", "delete")
            or args[:3] == ("mark", "set", "insert")
            or args[:2] in (("xview", "moveto"), ("xview", "scroll"),
                            ("yview", "moveto"), ("yview", "scroll"))
        )
        if changed:
            self.event_generate("<<Change>>", when="tail")
        return result


class LineNumbers(tk.Canvas):
    """The column of line numbers on the left of the editor."""

    def __init__(self, parent, text: tk.Text, font):
        super().__init__(parent, width=52, highlightthickness=0, bg=theme.GUTTER_BG)
        self._text = text
        self._font = font

    def redraw(self) -> None:
        self.delete("all")
        width = self.winfo_width()
        current_line = int(self._text.index("insert").split(".")[0])
        index = self._text.index("@0,0")
        previous = 0
        while True:
            info = self._text.dlineinfo(index)
            if info is None:
                break
            line_number = int(index.split(".")[0])
            if line_number <= previous:          # safety: stop if we stopped advancing
                break
            previous = line_number
            colour = theme.FG if line_number == current_line else theme.MUTED
            self.create_text(width - 10, info[1], anchor="ne", text=str(line_number),
                             font=self._font, fill=colour)
            index = self._text.index(f"{index}+1line")


class CodeEditor(ttk.Frame):
    def __init__(self, parent, fonts):
        super().__init__(parent)
        self.on_cursor_move: Callable[[int, int], None] | None = None
        self._highlight_job = None

        self.text = CodeText(
            self, wrap="none", undo=True, maxundo=-1, font=fonts["code"],
            bg=theme.EDITOR_BG, fg=theme.FG, insertbackground=theme.FG, insertwidth=2,
            selectbackground=theme.SELECTION, selectforeground="#ffffff",
            relief="flat", borderwidth=0, highlightthickness=0, padx=10, pady=8,
            spacing1=2, spacing3=2, tabs=("1c",))
        self.numbers = LineNumbers(self, self.text, fonts["code"])
        self.y_scroll = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.x_scroll = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=self.y_scroll.set, xscrollcommand=self.x_scroll.set)

        self.numbers.grid(row=0, column=0, sticky="ns")
        self.text.grid(row=0, column=1, sticky="nsew")
        self.y_scroll.grid(row=0, column=2, sticky="ns")
        self.x_scroll.grid(row=1, column=1, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

        self._configure_tags(fonts)
        self.text.bind("<<Change>>", self._on_change)
        self.text.bind("<Configure>", lambda e: self.numbers.redraw())
        self.text.bind("<Tab>", self._insert_spaces_for_tab)
        self.text.bind("<ButtonRelease-1>", lambda e: self._report_cursor())

    # ---- tags (colours) ---------------------------------------------------------
    def _configure_tags(self, fonts) -> None:
        t = self.text
        t.tag_configure("kw", foreground=theme.SYN_KEYWORD, font=fonts["code_bold"])
        t.tag_configure("num", foreground=theme.SYN_NUMBER)
        t.tag_configure("ident", foreground=theme.SYN_IDENT)
        t.tag_configure("op", foreground=theme.SYN_OPERATOR)
        t.tag_configure("punct", foreground=theme.SYN_PUNCT)
        t.tag_configure("lexerr", foreground=theme.ERROR, underline=True)
        t.tag_configure("errline", background=theme.ERROR_LINE_BG)
        t.tag_raise("sel")

    # ---- events -----------------------------------------------------------------
    def _on_change(self, _event=None) -> None:
        self.numbers.redraw()
        self._report_cursor()
        # Re-highlight shortly after typing stops (so fast typing stays smooth).
        if self._highlight_job is not None:
            self.after_cancel(self._highlight_job)
        self._highlight_job = self.after(120, self.highlight)

    def _report_cursor(self) -> None:
        if self.on_cursor_move:
            line, col = self.text.index("insert").split(".")
            self.on_cursor_move(int(line), int(col) + 1)

    def _insert_spaces_for_tab(self, _event) -> str:
        self.text.insert("insert", _TAB_AS_SPACES)
        return "break"

    # ---- public API ---------------------------------------------------------------
    def get_text(self) -> str:
        return self.text.get("1.0", "end-1c")

    def set_text(self, content: str) -> None:
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)
        self.text.edit_reset()          # a loaded file starts with a clean undo history
        self.text.mark_set("insert", "1.0")
        self.highlight()

    def clear(self) -> None:
        self.set_text("")

    def focus_editor(self) -> None:
        self.text.focus_set()

    def goto(self, line: int | None, column: int | None = None) -> None:
        """Move the cursor to line/column (1-based) and scroll there."""
        if line is None:
            return
        index = f"{line}.{max((column or 1) - 1, 0)}"
        self.text.mark_set("insert", index)
        self.text.see(index)
        self.text.focus_set()
        self._on_change()

    def mark_error_lines(self, lines) -> None:
        """Give every line in `lines` a reddish background (pass [] to clear)."""
        self.text.tag_remove("errline", "1.0", "end")
        for line in sorted(set(l for l in lines if l)):
            self.text.tag_add("errline", f"{line}.0", f"{line}.0 lineend+1c")

    def highlight(self) -> None:
        """Colour the text using the real DFA scanner."""
        self._highlight_job = None
        for tag in ("kw", "num", "ident", "op", "punct", "lexerr"):
            self.text.tag_remove(tag, "1.0", "end")
        tokens, errors = Lexer(self.get_text()).scan()
        for token in tokens:
            tag = _TAG_FOR_TOKEN.get(token.type)
            if tag:
                start = f"{token.line}.{token.column - 1}"
                self.text.tag_add(tag, start, f"{start}+{len(token.lexeme)}c")
        for error in errors:
            lexeme = error.message.split(": ", 1)[-1]
            start = f"{error.line}.{error.column - 1}"
            self.text.tag_add("lexerr", start, f"{start}+{len(lexeme)}c")
