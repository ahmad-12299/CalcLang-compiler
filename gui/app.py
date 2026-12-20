"""Main window of the CalcLang Compiler.

This file only builds the window and connects the buttons to the compiler:
every button calls core.pipeline.analyze() and then shows the result in the panels.
There is no compiler logic here.
"""

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from core.errors import CalcLangError
from core.pipeline import PipelineResult, analyze
from gui import theme
from gui.editor import CodeEditor
from gui.panels import BytecodePanel, ErrorsPanel, OutputPanel, ParsingPanel, SymbolTablePanel, TokensPanel

APP_NAME = "CalcLang Compiler"
APP_DESCRIPTION = "Scanner (DFA) + recursive-descent parser + code generator + virtual machine for a calculator language"
EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"
FALLBACK_SAMPLE = "x = 10;\ny = 5;\nz = x + y * 2;\nprint(z);\n"
FILE_TYPES = [("CalcLang programs", "*.calc"), ("Text files", "*.txt"), ("All files", "*.*")]


class InternalError(CalcLangError):
    """Used only if something unexpected goes wrong inside the app itself."""
    kind = "Internal Error"


class CalcLangApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.current_file: Path | None = None

        root.title(APP_NAME)
        # Size the window to the screen (a 1366x768 laptop must not get a taller window).
        # Pixel sizes are multiplied by the display-scaling factor (125% / 150% on many
        # Windows laptops makes text wider, so the window must grow with it).
        scale = max(1.0, root.winfo_fpixels("1i") / 96)
        width = min(int(1180 * scale), root.winfo_screenwidth() - 60)
        height = min(int(800 * scale), root.winfo_screenheight() - 120)
        root.geometry(f"{width}x{height}")
        root.minsize(min(int(1000 * scale), width), min(int(640 * scale), height))
        root.configure(bg=theme.BG)
        self.fonts = theme.make_fonts(root)
        theme.apply_style(root, self.fonts)
        root.report_callback_exception = self._on_unexpected_exception   # never crash silently

        # The status bar must be packed BEFORE the expanding main area, otherwise the
        # main area takes all the space and the status bar is clipped away.
        self._build_statusbar(root)
        container = ttk.Frame(root, padding=(16, 12, 16, 0))
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(2, weight=1)

        self._build_header(container).grid(row=0, column=0, sticky="ew")
        self.toolbar = self._build_toolbar(container)
        self.toolbar.grid(row=1, column=0, sticky="ew", pady=(12, 10))
        self._build_workspace(container).grid(row=2, column=0, sticky="nsew")

        self._bind_shortcuts()
        self._load_initial_sample()
        self._sash_job = root.after(80, self._place_sash)
        root.bind("<Destroy>", self._on_root_destroy, add="+")
        self.editor.focus_editor()

    # ------------------------------------------------------------------ building
    def _build_header(self, parent) -> ttk.Frame:
        header = ttk.Frame(parent)
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text=APP_NAME, style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, text=APP_DESCRIPTION, style="Subtitle.TLabel").grid(
            row=1, column=0, sticky="w")
        self.status_label = ttk.Label(header, text="", font=self.fonts["ui_bold"])
        self.status_label.grid(row=0, column=1, rowspan=2, sticky="e")
        self._set_status("Ready", "ready")
        return header

    def _build_toolbar(self, parent) -> ttk.Frame:
        bar = ttk.Frame(parent)
        ttk.Button(bar, text="Run / Interpret", style="Accent.TButton",
                   command=self.run_program).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Compile & Run", style="Tool.TButton",
                   command=self.compile_program).pack(side="left", padx=3)
        ttk.Button(bar, text="Scan Tokens", style="Tool.TButton",
                   command=self.scan_tokens).pack(side="left", padx=3)
        ttk.Button(bar, text="Parse Program", style="Tool.TButton",
                   command=self.parse_program).pack(side="left", padx=3)
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=10, pady=4)
        ttk.Button(bar, text="Clear Editor", style="Tool.TButton",
                   command=self.clear_editor).pack(side="left", padx=3)
        ttk.Button(bar, text="Open File", style="Tool.TButton",
                   command=self.open_file).pack(side="left", padx=3)
        ttk.Button(bar, text="Save File", style="Tool.TButton",
                   command=self.save_file).pack(side="left", padx=3)
        self._build_samples_menu(bar).pack(side="left", padx=3)
        return bar

    def _build_samples_menu(self, parent) -> ttk.Menubutton:
        button = ttk.Menubutton(parent, text="Samples", style="Tool.TMenubutton")
        menu = tk.Menu(button, tearoff=0, bg=theme.PANEL, fg=theme.FG, borderwidth=0,
                       activebackground=theme.ACCENT, activeforeground="#0f1220",
                       font=self.fonts["ui"])
        samples = sorted(EXAMPLES_DIR.glob("*.calc")) if EXAMPLES_DIR.is_dir() else []
        for path in samples:
            menu.add_command(label=path.name, command=lambda p=path: self.load_sample(p))
        if not samples:
            menu.add_command(label="(no sample files found)", state="disabled")
        button["menu"] = menu
        return button

    def _build_workspace(self, parent) -> tk.PanedWindow:
        self.paned = tk.PanedWindow(parent, orient="vertical", sashwidth=8, bg=theme.BG,
                                    sashrelief="flat", opaqueresize=True, borderwidth=0)
        # Top: source editor with a small title strip
        editor_box = ttk.Frame(self.paned)
        strip = ttk.Frame(editor_box, style="Panel.TFrame")
        strip.grid(row=0, column=0, sticky="ew")
        ttk.Label(strip, text="Source Code", style="Section.TLabel").pack(side="left")
        self.file_label = ttk.Label(strip, text="Untitled", style="SectionMuted.TLabel")
        self.file_label.pack(side="right")
        self.editor = CodeEditor(editor_box, self.fonts)
        self.editor.grid(row=1, column=0, sticky="nsew")
        self.editor.on_cursor_move = self._update_cursor_label
        editor_box.rowconfigure(1, weight=1)
        editor_box.columnconfigure(0, weight=1)

        # Bottom: the output tabs
        self.notebook = ttk.Notebook(self.paned)
        self.tokens_panel = TokensPanel(self.notebook)
        self.parsing_panel = ParsingPanel(self.notebook, self.fonts)
        self.bytecode_panel = BytecodePanel(self.notebook, self.fonts)
        self.symbols_panel = SymbolTablePanel(self.notebook)
        self.errors_panel = ErrorsPanel(self.notebook, on_select=self.editor.goto)
        self.output_panel = OutputPanel(self.notebook, self.fonts)
        self.notebook.add(self.tokens_panel, text="Tokens")
        self.notebook.add(self.parsing_panel, text="Parsing")
        self.notebook.add(self.bytecode_panel, text="Bytecode")
        self.notebook.add(self.symbols_panel, text="Symbol Table")
        self.notebook.add(self.errors_panel, text="Errors")
        self.notebook.add(self.output_panel, text="Output")

        self.paned.add(editor_box, stretch="always", minsize=160)
        self.paned.add(self.notebook, stretch="always", minsize=170)
        return self.paned

    def _build_statusbar(self, root) -> None:
        bar = ttk.Frame(root, padding=(16, 6))
        bar.pack(fill="x", side="bottom")
        self.cursor_label = ttk.Label(bar, text="Ln 1, Col 1", style="Status.TLabel")
        self.cursor_label.pack(side="left")
        ttk.Label(bar, style="Status.TLabel",
                  text="F5 Run   F6 Scan   F7 Parse   F8 Compile   Ctrl+O Open   Ctrl+S Save").pack(side="right")

    def _on_root_destroy(self, event) -> None:
        """Cancel the pending start-up timer if the window is closed before it fires."""
        if event.widget is self.root and self._sash_job is not None:
            try:
                self.root.after_cancel(self._sash_job)
            except tk.TclError:
                pass
            self._sash_job = None

    def _place_sash(self) -> None:
        """Start with the editor taking roughly the top half of the window."""
        self._sash_job = None
        try:
            self.paned.update_idletasks()
            self.paned.sash_place(0, 0, int(self.paned.winfo_height() * 0.46))
        except tk.TclError:
            pass

    def _bind_shortcuts(self) -> None:
        r = self.root
        r.bind("<F5>", lambda e: self.run_program())
        r.bind("<Control-Return>", lambda e: self.run_program())
        r.bind("<F6>", lambda e: self.scan_tokens())
        r.bind("<F7>", lambda e: self.parse_program())
        r.bind("<F8>", lambda e: self.compile_program())
        r.bind("<Control-s>", lambda e: self.save_file())
        r.bind("<Control-o>", lambda e: self.open_file())
        # Tk's Text widget already uses Ctrl+O to insert a newline; stop that.
        self.editor.text.bind("<Control-o>", lambda e: (self.open_file(), "break")[1])

    # ------------------------------------------------------------------ status helpers
    def _set_status(self, message: str, level: str) -> None:
        colour = {"ready": theme.MUTED, "ok": theme.OK, "error": theme.ERROR}[level]
        self.status_label.configure(text=f"\u25CF  {message}", foreground=colour)

    def _update_cursor_label(self, line: int, column: int) -> None:
        self.cursor_label.configure(text=f"Ln {line}, Col {column}")

    def _set_file_label(self, text: str) -> None:
        self.file_label.configure(text=text)

    # ------------------------------------------------------------------ compiler actions
    def scan_tokens(self) -> None:
        self._execute("scan")

    def parse_program(self) -> None:
        self._execute("parse")

    def run_program(self) -> None:
        self._execute("run")

    def compile_program(self) -> None:
        self._execute("compile")

    def _execute(self, stage: str) -> None:
        """Run the compiler up to `stage` on the editor text and show everything."""
        try:
            result = analyze(self.editor.get_text(), stage)
        except Exception as exc:                 # defensive: the app must never crash
            self._show_internal_error(exc)
            return
        self._display(result)

    def _display(self, result: PipelineResult) -> None:
        self._reset_panels()

        # Tokens tab: filled for every action.
        self.tokens_panel.set_tokens(result.tokens)

        # Parsing tab
        if result.parsed:
            n = len(result.syntax_errors)
            if n:
                self.parsing_panel.set_result(
                    f"{n} syntax error{'s' if n != 1 else ''} found. "
                    "Tree of the statements that did parse:", False, result.tree_text)
            else:
                self.parsing_panel.set_result(
                    "Parsing successful: the program follows the CalcLang grammar.",
                    True, result.tree_text)
        elif result.stage != "scan":
            self.parsing_panel.set_skipped(
                "Parsing skipped: the scanner found lexical errors. Fix them first.")

        # Bytecode tab (only the compile action fills it)
        if result.compiled:
            self.bytecode_panel.set_result(
                f"Compilation successful: {len(result.bytecode)} instructions for the stack machine.",
                True, result.bytecode_text)
        elif result.stage == "compile":
            self.bytecode_panel.set_skipped(
                "No code generated: fix the errors listed in the Errors tab first.")

        # Symbol table and output tabs
        if result.executed:
            self.symbols_panel.set_symbols(result.symbols)
            self.output_panel.set_output(result.output, stopped_by_error=bool(result.runtime_errors))
        elif result.stage in ("run", "compile"):
            self.output_panel.set_skipped("Nothing was run: fix the errors listed in the Errors tab.")

        # Errors tab + editor highlights
        errors = result.errors
        self.errors_panel.set_errors(errors)
        self.notebook.tab(self.errors_panel, text=f"Errors ({len(errors)})" if errors else "Errors")
        self.editor.mark_error_lines([e.line for e in errors])

        # Header status and which tab to show
        message, level = result.status
        self._set_status(message, level)
        if result.stage == "scan":
            self.notebook.select(self.tokens_panel)
        elif result.stage == "parse":
            self.notebook.select(self.parsing_panel)
        elif result.stage == "compile":
            self.notebook.select(self.errors_panel if errors else self.bytecode_panel)
        else:
            self.notebook.select(self.errors_panel if errors else self.output_panel)

    def _reset_panels(self) -> None:
        """Return every panel to its empty state (so no stale results stay on screen)."""
        for panel in (self.tokens_panel, self.parsing_panel, self.bytecode_panel, self.symbols_panel,
                      self.errors_panel, self.output_panel):
            panel.clear()
        self.notebook.tab(self.errors_panel, text="Errors")
        self.editor.mark_error_lines([])

    # ------------------------------------------------------------------ unexpected failures
    def _show_internal_error(self, exc: BaseException) -> None:
        self._reset_panels()
        error = InternalError(f"{type(exc).__name__}: {exc}")
        self.errors_panel.set_errors([error])
        self.notebook.tab(self.errors_panel, text="Errors (1)")
        self.notebook.select(self.errors_panel)
        self._set_status("Internal error (the app is still running)", "error")

    def _on_unexpected_exception(self, exc_type, exc, tb) -> None:
        """Tk calls this when any button/event handler raises."""
        self._show_internal_error(exc)

    # ------------------------------------------------------------------ editor / file actions
    def clear_editor(self) -> None:
        self.editor.clear()
        self.current_file = None
        self._set_file_label("Untitled")
        self._reset_panels()
        self._set_status("Editor cleared", "ready")
        self.editor.focus_editor()

    def load_sample(self, path: Path) -> None:
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as exc:
            messagebox.showerror(APP_NAME, f"Could not load the sample:\n{exc}")
            return
        self.editor.set_text(content)
        self.current_file = None
        self._set_file_label(f"Sample: {path.name}")
        self._reset_panels()
        self._set_status(f"Loaded sample {path.name}", "ready")
        self.editor.focus_editor()

    def open_file(self) -> None:
        name = filedialog.askopenfilename(title="Open CalcLang program", filetypes=FILE_TYPES)
        if not name:
            return
        path = Path(name)
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            messagebox.showerror(APP_NAME, f"Could not open the file:\n{exc}")
            return
        self.editor.set_text(content)
        self.current_file = path
        self._set_file_label(path.name)
        self._reset_panels()
        self._set_status(f"Opened {path.name}", "ready")
        self.editor.focus_editor()

    def save_file(self) -> None:
        path = self.current_file
        if path is None:
            name = filedialog.asksaveasfilename(
                title="Save CalcLang program", defaultextension=".calc", filetypes=FILE_TYPES)
            if not name:
                return
            path = Path(name)
        try:
            path.write_text(self.editor.get_text(), encoding="utf-8")
        except OSError as exc:
            messagebox.showerror(APP_NAME, f"Could not save the file:\n{exc}")
            return
        self.current_file = path
        self._set_file_label(path.name)
        self._set_status(f"Saved {path.name}", "ok")

    def _load_initial_sample(self) -> None:
        first = EXAMPLES_DIR / "basic.calc"
        if first.is_file():
            self.load_sample(first)
        else:
            self.editor.set_text(FALLBACK_SAMPLE)
        self._set_status("Ready", "ready")


def main() -> None:
    if sys.version_info < (3, 11):
        sys.exit("CalcLang Compiler needs Python 3.11 or newer.")
    if sys.platform == "win32":
        try:                       # sharper text on high-DPI Windows screens
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    CalcLangApp(root)
    root.mainloop()
