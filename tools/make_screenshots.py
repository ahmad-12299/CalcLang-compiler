"""Takes screenshots of the REAL application for the project report.

Needs Tkinter and a display. On a desktop just run it; on headless Linux:
    xvfb-run -a -s "-screen 0 1400x900x24" python tools/make_screenshots.py

Writes docs/images/gui_*.png (needs ImageMagick's `import` command, or edit snap() to use
your own screenshot tool).
"""
import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gui.app import CalcLangApp  # noqa: E402

OUT = ROOT / "docs" / "images"
MAIN_PROGRAM = ("x = 10;\ny = 5;\nz = x + y * 2;\nprint(z);\n"
                "print(2 ^ 3 ^ 2);\nprint((10 + 5) * 2);\n")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    app = CalcLangApp(root)
    root.update()
    root.after(250)
    root.update()

    def snap(name: str) -> None:
        root.update_idletasks()
        root.update()
        w, h = root.winfo_width(), root.winfo_height()
        target = OUT / f"gui_{name}.png"
        subprocess.run(["import", "-window", "root", "-crop", f"{w}x{h}+0+0", "+repage", str(target)],
                       check=True)
        print("wrote", target.relative_to(ROOT))

    def new_program(text: str) -> None:
        app.editor.set_text(text)
        app.current_file = None
        app._set_file_label("Untitled")

    new_program(MAIN_PROGRAM)
    app.run_program()
    snap("run_output")
    app.scan_tokens()
    snap("tokens")
    app.parse_program()
    snap("parse_tree")
    app.compile_program()
    snap("bytecode")
    app.run_program()
    app.notebook.select(app.symbols_panel)
    snap("symbol_table")

    app.load_sample(ROOT / "examples" / "errors.calc")
    app.run_program()
    snap("errors_lexical")

    new_program("a = 1 +;\nb = 2\nc = (3;\nprint(b);\n")
    app.run_program()
    snap("errors_syntax")

    new_program("x = 10;\ny = 0;\nprint(x);\nprint(x / y);\nprint(z);\n")
    app.run_program()
    snap("errors_runtime")
    root.destroy()


if __name__ == "__main__":
    main()
