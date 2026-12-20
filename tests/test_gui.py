"""Tests for the Tkinter GUI. They drive the REAL window by calling its handlers.

They are skipped automatically when Tkinter or a display is not available
(for example on a headless server). On Linux without a screen, run them with:
    xvfb-run -a python -m unittest tests.test_gui
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import tkinter as tk
    _root = tk.Tk()
    _root.destroy()
    HAVE_DISPLAY = True
except Exception:          # no tkinter installed, or no display
    HAVE_DISPLAY = False

if HAVE_DISPLAY:
    from gui import app as app_module
    from gui.app import CalcLangApp

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def rows(tree):
    """All rows of a Treeview as lists of strings."""
    return [[str(v) for v in tree.item(i, "values")] for i in tree.get_children()]


def panel_text(text_widget):
    return text_widget.get("1.0", "end-1c")


@unittest.skipUnless(HAVE_DISPLAY, "Tkinter or a display is not available")
class TestGui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.app = CalcLangApp(cls.root)
        cls.root.update()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        self.app.clear_editor()
        self.root.update()

    def type_and(self, source, action):
        self.app.editor.set_text(source)
        action()
        self.root.update()

    def selected_tab(self):
        return self.app.notebook.tab(self.app.notebook.select(), "text")

    # ---- startup -------------------------------------------------------------------------
    def test_window_title_and_six_tabs(self):
        self.assertEqual(self.root.title(), "CalcLang Compiler")
        tabs = [self.app.notebook.tab(t, "text") for t in self.app.notebook.tabs()]
        self.assertEqual(tabs, ["Tokens", "Parsing", "Bytecode", "Symbol Table", "Errors", "Output"])

    def test_initial_sample_is_loaded_on_startup(self):
        fresh_root = tk.Tk()
        try:
            fresh = CalcLangApp(fresh_root)
            self.assertIn("print(z)", fresh.editor.get_text())
        finally:
            fresh_root.destroy()

    # ---- layout (these caught two real bugs when first checked on screen) ------------------------
    def test_status_bar_is_visible_inside_the_window(self):
        self.root.update()
        label = self.app.cursor_label
        self.assertTrue(label.winfo_viewable())
        bottom = label.winfo_rooty() + label.winfo_height()
        window_bottom = self.root.winfo_rooty() + self.root.winfo_height()
        self.assertLessEqual(bottom, window_bottom)
        self.assertGreater(label.winfo_height(), 8)          # not squeezed to nothing

    def test_toolbar_buttons_fit_at_the_minimum_window_size(self):
        min_w, min_h = self.root.minsize()
        original = self.root.geometry().split("+")[0]        # e.g. "1180x800"
        self.root.geometry(f"{min_w}x{min_h}")
        self.root.update()
        try:
            buttons = [w for w in self.app.toolbar.winfo_children()
                       if w.winfo_class() in ("TButton", "TMenubutton")]
            self.assertEqual(len(buttons), 8)
            for button in buttons:
                self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth(),
                                        f"{button.cget('text')} is clipped")
        finally:
            self.root.geometry(original)
            self.root.update()

    def test_main_py_starts_from_any_working_folder(self):
        """`python main.py` must open the window without errors, even when started elsewhere."""
        import subprocess
        import sys
        import time
        main_py = Path(__file__).resolve().parent.parent / "main.py"
        with tempfile.TemporaryDirectory() as elsewhere:
            proc = subprocess.Popen([sys.executable, str(main_py)], cwd=elsewhere,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                time.sleep(2)
                self.assertIsNone(proc.poll(), "main.py exited early")
            finally:
                proc.terminate()
                _, err = proc.communicate(timeout=10)
            self.assertEqual(err.decode(), "")

    def test_window_never_exceeds_the_screen(self):
        self.assertLessEqual(self.root.winfo_width(), self.root.winfo_screenwidth())
        self.assertLessEqual(self.root.winfo_height(), self.root.winfo_screenheight())

    # ---- Run -----------------------------------------------------------------------------
    def test_run_shows_output_symbols_tokens_and_tree(self):
        self.type_and("x = 10; y = 5; z = x + y * 2; print(z);", self.app.run_program)
        self.assertEqual(panel_text(self.app.output_panel.text).strip(), "20")
        self.assertEqual(rows(self.app.symbols_panel.tree),
                         [["x", "10", "int", "1"], ["y", "5", "int", "1"], ["z", "20", "int", "1"]])
        self.assertEqual(len(rows(self.app.tokens_panel.tree)), 22)      # 21 tokens + EOF
        self.assertIn("Add (+)", panel_text(self.app.parsing_panel.text))
        self.assertEqual(rows(self.app.errors_panel.tree), [])
        self.assertEqual(self.selected_tab(), "Output")
        self.assertIn("Run finished", self.app.status_label.cget("text"))

    def test_assignment_examples_through_the_gui(self):
        cases = {
            "a = (10 + 5) * 2; print(a);": "30",
            "x = 2 ^ 3 ^ 2; print(x);": "512",
            "a = 10; b = 20; c = a + b * 2; print(c);": "50",
        }
        for source, expected in cases.items():
            self.type_and(source, self.app.run_program)
            self.assertEqual(panel_text(self.app.output_panel.text).strip(), expected, source)

    def test_multiple_prints_appear_in_order(self):
        self.type_and("print(1);\nprint(2);\nprint(3);", self.app.run_program)
        self.assertEqual(panel_text(self.app.output_panel.text).split(), ["1", "2", "3"])

    # ---- Compile & Run ---------------------------------------------------------------------------
    def test_compile_shows_bytecode_output_and_symbols(self):
        self.type_and("x = 2 + 3 * 4; print(x);", self.app.compile_program)
        listing = panel_text(self.app.bytecode_panel.text)
        for expected in ("PUSH 2", "MUL", "ADD", "STORE x", "LOAD x", "PRINT"):
            self.assertIn(expected, listing)
        self.assertEqual(panel_text(self.app.output_panel.text).strip(), "14")
        self.assertEqual(rows(self.app.symbols_panel.tree), [["x", "14", "int", "1"]])
        self.assertEqual(self.selected_tab(), "Bytecode")
        self.assertIn("Compiled to", self.app.status_label.cget("text"))

    def test_compile_with_syntax_error_shows_no_bytecode(self):
        self.type_and("print(3 + 4;", self.app.compile_program)
        self.assertEqual(panel_text(self.app.bytecode_panel.text), "")
        self.assertIn("No code generated", self.app.bytecode_panel.status.cget("text"))
        self.assertEqual(self.selected_tab(), "Errors (1)")
        self.assertIn("Compilation failed", self.app.status_label.cget("text"))

    def test_compile_runtime_error_keeps_bytecode_and_earlier_output(self):
        self.type_and("print(1);\nprint(2 / 0);", self.app.compile_program)
        self.assertIn("DIV", panel_text(self.app.bytecode_panel.text))
        self.assertEqual(panel_text(self.app.output_panel.text).split()[0], "1")
        self.assertEqual(rows(self.app.errors_panel.tree)[0][3], "Division by zero.")
        self.assertEqual(self.selected_tab(), "Errors (1)")

    def test_interpret_run_leaves_the_bytecode_tab_empty(self):
        self.type_and("print(1);", self.app.compile_program)
        self.type_and("print(1);", self.app.run_program)
        self.assertEqual(panel_text(self.app.bytecode_panel.text), "")

    def test_f8_shortcut_compiles(self):
        self.app.editor.set_text("print(5);")
        self.root.event_generate("<F8>")
        self.root.update()
        self.assertIn("PRINT", panel_text(self.app.bytecode_panel.text))

    # ---- Scan / Parse buttons ---------------------------------------------------------------------
    def test_scan_fills_only_tokens(self):
        self.type_and("x = 1;", self.app.scan_tokens)
        self.assertEqual([r[1] for r in rows(self.app.tokens_panel.tree)],
                         ["IDENTIFIER", "ASSIGN", "NUMBER", "SEMICOLON", "EOF"])
        self.assertEqual(rows(self.app.symbols_panel.tree), [])
        self.assertEqual(panel_text(self.app.parsing_panel.text), "")
        self.assertEqual(self.selected_tab(), "Tokens")

    def test_token_rows_show_type_lexeme_line_column(self):
        self.type_and("x = 10;\ny = 2;", self.app.scan_tokens)
        self.assertEqual(rows(self.app.tokens_panel.tree)[2], ["3", "NUMBER", "10", "1", "5"])
        self.assertEqual(rows(self.app.tokens_panel.tree)[4], ["5", "IDENTIFIER", "y", "2", "1"])

    def test_parse_shows_tree_but_does_not_run(self):
        self.type_and("print(2 ^ 3 ^ 2);", self.app.parse_program)
        self.assertIn("Power (^)", panel_text(self.app.parsing_panel.text))
        self.assertEqual(panel_text(self.app.output_panel.text), "")
        self.assertEqual(rows(self.app.symbols_panel.tree), [])
        self.assertEqual(self.selected_tab(), "Parsing")
        self.assertIn("Parsed successfully", self.app.status_label.cget("text"))

    def test_results_from_an_earlier_run_do_not_linger(self):
        self.type_and("x = 1; print(x);", self.app.run_program)
        self.assertEqual(len(rows(self.app.symbols_panel.tree)), 1)
        self.app.scan_tokens()
        self.assertEqual(rows(self.app.symbols_panel.tree), [])
        self.assertEqual(panel_text(self.app.output_panel.text), "")

    # ---- errors -------------------------------------------------------------------------------
    def test_lexical_error_is_listed_and_highlighted(self):
        self.type_and("x = 10 @ 5;", self.app.run_program)
        self.assertEqual(rows(self.app.errors_panel.tree),
                         [["Lexical Error", "1", "8", "Invalid character: @"]])
        self.assertEqual(self.selected_tab(), "Errors (1)")
        self.assertTrue(self.app.editor.text.tag_ranges("errline"))
        self.assertTrue(self.app.editor.text.tag_ranges("lexerr"))
        self.assertIn("lexical error", self.app.status_label.cget("text"))
        self.assertIn("Parsing skipped", self.app.parsing_panel.status.cget("text"))

    def test_syntax_error_message_matches_assignment_example(self):
        self.type_and("x = 10 + ;", self.app.run_program)
        (row,) = rows(self.app.errors_panel.tree)
        self.assertEqual((row[0], row[1]), ("Syntax Error", "1"))
        self.assertIn("Expected: NUMBER, IDENTIFIER or LEFT_PAREN", row[3])
        self.assertIn("Nothing was run", self.app.output_panel.hint.cget("text"))

    def test_missing_semicolon_and_missing_parenthesis(self):
        self.type_and("x = 10\nprint(x;", self.app.run_program)
        messages = [r[3] for r in rows(self.app.errors_panel.tree)]
        self.assertTrue(any("Missing semicolon" in m for m in messages))
        self.assertTrue(any("Missing closing parenthesis" in m for m in messages))

    def test_runtime_errors_division_by_zero_and_undefined_variable(self):
        self.type_and("print(1);\nx = 10 / 0;", self.app.run_program)
        (row,) = rows(self.app.errors_panel.tree)
        self.assertEqual((row[0], row[1], row[3]), ("Runtime Error", "2", "Division by zero."))
        self.assertEqual(panel_text(self.app.output_panel.text).split("\n")[0], "1")   # earlier output kept
        self.type_and("print(y);", self.app.run_program)
        (row,) = rows(self.app.errors_panel.tree)
        self.assertEqual(row[3], "Variable 'y' is not defined.")

    def test_errors_tab_count_resets_after_a_good_run(self):
        self.type_and("@", self.app.run_program)
        self.assertEqual(self.selected_tab(), "Errors (1)")
        self.type_and("print(1);", self.app.run_program)
        tabs = [self.app.notebook.tab(t, "text") for t in self.app.notebook.tabs()]
        self.assertIn("Errors", tabs)
        self.assertFalse(self.app.editor.text.tag_ranges("errline"))

    def test_double_click_on_error_jumps_to_the_line(self):
        self.type_and("print(1);\nprint(2);\nx = 5 / 0;", self.app.run_program)
        tree = self.app.errors_panel.tree
        tree.selection_set(tree.get_children()[0])
        self.app.errors_panel._double_clicked(None)
        self.assertEqual(self.app.editor.text.index("insert").split(".")[0], "3")

    # ---- editor --------------------------------------------------------------------------------
    def test_syntax_highlighting_uses_the_scanner(self):
        self.app.editor.set_text("print(x + 12);")
        text = self.app.editor.text
        self.assertIn("kw", text.tag_names("1.0"))          # print
        self.assertIn("num", text.tag_names("1.10"))        # 12
        self.assertIn("op", text.tag_names("1.8"))          # +

    def test_line_numbers_follow_the_text(self):
        self.app.editor.set_text("a = 1;\nb = 2;\nc = 3;")
        self.root.update()
        numbers = [self.app.editor.numbers.itemcget(i, "text")
                   for i in self.app.editor.numbers.find_all()]
        self.assertEqual(sorted(numbers), ["1", "2", "3"])

    def test_tab_key_inserts_spaces(self):
        self.app.editor.text.event_generate("<Tab>")
        self.assertEqual(self.app.editor.get_text(), "    ")

    def test_cursor_position_label(self):
        self.app.editor.set_text("abc\ndef")
        self.app.editor.goto(2, 3)
        self.assertEqual(self.app.cursor_label.cget("text"), "Ln 2, Col 3")

    def test_clear_editor_resets_everything(self):
        self.type_and("x = 1; print(x);", self.app.run_program)
        self.app.clear_editor()
        self.assertEqual(self.app.editor.get_text(), "")
        self.assertEqual(rows(self.app.tokens_panel.tree), [])
        self.assertEqual(rows(self.app.symbols_panel.tree), [])
        self.assertEqual(panel_text(self.app.output_panel.text), "")

    def test_empty_program_runs_without_problems(self):
        self.type_and("", self.app.run_program)
        self.assertIn("no output", self.app.status_label.cget("text"))

    # ---- files and samples --------------------------------------------------------------------------------
    def test_every_example_file_can_be_loaded_and_run(self):
        files = sorted(EXAMPLES.glob("*.calc"))
        self.assertGreaterEqual(len(files), 5)
        for path in files:
            self.app.load_sample(path)
            self.app.run_program()                          # must not raise
            self.assertIn(path.name, self.app.file_label.cget("text"))

    def test_save_then_open_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "prog.calc"
            self.app.editor.set_text("x = 42;\nprint(x);")
            with mock.patch.object(app_module.filedialog, "asksaveasfilename", return_value=str(target)):
                self.app.save_file()
            self.assertEqual(target.read_text(encoding="utf-8"), "x = 42;\nprint(x);")
            self.app.clear_editor()
            with mock.patch.object(app_module.filedialog, "askopenfilename", return_value=str(target)):
                self.app.open_file()
            self.assertEqual(self.app.editor.get_text(), "x = 42;\nprint(x);")
            self.assertEqual(self.app.file_label.cget("text"), "prog.calc")
            # Saving again goes to the same file without asking.
            self.app.editor.set_text("print(1);")
            with mock.patch.object(app_module.filedialog, "asksaveasfilename") as ask:
                self.app.save_file()
                ask.assert_not_called()
            self.assertEqual(target.read_text(encoding="utf-8"), "print(1);")

    def test_cancelling_dialogs_changes_nothing(self):
        self.app.editor.set_text("keep me")
        with mock.patch.object(app_module.filedialog, "askopenfilename", return_value=""):
            self.app.open_file()
        with mock.patch.object(app_module.filedialog, "asksaveasfilename", return_value=""):
            self.app.save_file()
        self.assertEqual(self.app.editor.get_text(), "keep me")

    def test_opening_a_missing_file_shows_error_dialog_not_crash(self):
        with mock.patch.object(app_module.filedialog, "askopenfilename", return_value="/no/such/file.calc"), \
                mock.patch.object(app_module.messagebox, "showerror") as dialog:
            self.app.open_file()
        dialog.assert_called_once()

    # ---- robustness ---------------------------------------------------------------------------------------
    def test_unexpected_internal_failure_does_not_crash_the_app(self):
        with mock.patch.object(app_module, "analyze", side_effect=RuntimeError("boom")):
            self.app.run_program()
        (row,) = rows(self.app.errors_panel.tree)
        self.assertEqual(row[0], "Internal Error")
        self.assertIn("boom", row[3])
        self.type_and("print(7);", self.app.run_program)      # still usable afterwards
        self.assertEqual(panel_text(self.app.output_panel.text).strip(), "7")

    def test_huge_input_does_not_freeze_the_gui(self):
        self.type_and("x = 9 ^ 9 ^ 9;\nprint(" + "(" * 300 + "1" + ")" * 300 + ");", self.app.run_program)
        self.assertTrue(rows(self.app.errors_panel.tree))


if __name__ == "__main__":
    unittest.main()
