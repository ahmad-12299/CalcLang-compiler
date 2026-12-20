"""Colours, fonts and ttk styling for the CalcLang Compiler (dark theme)."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# ---- colour palette ---------------------------------------------------------
BG = "#16161e"            # window background
PANEL = "#1f2335"         # headers, tab strip, table headings
EDITOR_BG = "#1a1b26"     # editor and table bodies
GUTTER_BG = "#16161e"     # line-number column
BORDER = "#2a2e45"
FG = "#c0caf5"            # normal text
MUTED = "#6b7394"         # hints, line numbers
ACCENT = "#7aa2f7"        # blue
ACCENT_HOVER = "#9ab8ff"
BTN = "#2a2f4a"
BTN_HOVER = "#363c5e"
BTN_PRESS = "#222640"
SELECTION = "#33467c"
OK = "#9ece6a"            # green
ERROR = "#f7768e"         # red
WARN = "#e0af68"          # amber
ERROR_LINE_BG = "#3a2233"

# Syntax-highlighting colours
SYN_KEYWORD = "#bb9af7"   # print
SYN_NUMBER = "#ff9e64"
SYN_IDENT = "#c0caf5"
SYN_OPERATOR = "#89ddff"
SYN_PUNCT = "#8089b3"     # ( ) ;

# ---- fonts ------------------------------------------------------------------
_CODE_FONTS = ("Cascadia Code", "Consolas", "JetBrains Mono", "DejaVu Sans Mono", "Menlo",
               "Courier New", "Courier")
_UI_FONTS = ("Segoe UI", "Helvetica Neue", "DejaVu Sans", "Arial", "Helvetica")


def _first_available(root: tk.Misc, candidates) -> str:
    installed = set(tkfont.families(root))
    for name in candidates:
        if name in installed:
            return name
    return tkfont.nametofont("TkDefaultFont").actual("family")


def make_fonts(root: tk.Misc) -> dict[str, tkfont.Font]:
    """Create the named fonts used across the app (monospace for code, sans for UI)."""
    code = _first_available(root, _CODE_FONTS)
    ui = _first_available(root, _UI_FONTS)
    return {
        "code": tkfont.Font(root=root, family=code, size=12),
        "code_bold": tkfont.Font(root=root, family=code, size=12, weight="bold"),
        "ui": tkfont.Font(root=root, family=ui, size=10),
        "ui_bold": tkfont.Font(root=root, family=ui, size=10, weight="bold"),
        "title": tkfont.Font(root=root, family=ui, size=18, weight="bold"),
        "small": tkfont.Font(root=root, family=ui, size=9),
    }


def apply_style(root: tk.Misc, fonts: dict[str, tkfont.Font]) -> ttk.Style:
    """Configure every ttk widget style used by the app."""
    style = ttk.Style(root)
    style.theme_use("clam")      # the only built-in theme that lets us recolour everything

    style.configure(".", background=BG, foreground=FG, fieldbackground=EDITOR_BG,
                    font=fonts["ui"], bordercolor=BORDER, lightcolor=BG, darkcolor=BG,
                    troughcolor=BG, focuscolor=BG, borderwidth=0)
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("TLabel", background=BG, foreground=FG)
    style.configure("Panel.TLabel", background=PANEL, foreground=FG)
    style.configure("Title.TLabel", background=BG, foreground=ACCENT, font=fonts["title"])
    style.configure("Subtitle.TLabel", background=BG, foreground=MUTED)
    style.configure("Hint.TLabel", background=EDITOR_BG, foreground=MUTED, padding=(10, 6))
    style.configure("Section.TLabel", background=PANEL, foreground=FG, font=fonts["ui_bold"],
                    padding=(10, 6))
    style.configure("SectionMuted.TLabel", background=PANEL, foreground=MUTED, padding=(10, 6))
    style.configure("Status.TLabel", background=BG, foreground=MUTED, font=fonts["small"])

    # Buttons
    style.configure("Tool.TButton", background=BTN, foreground=FG, padding=(5, 7),
                    borderwidth=0, relief="flat", focusthickness=0)
    style.map("Tool.TButton", background=[("pressed", BTN_PRESS), ("active", BTN_HOVER)])
    style.configure("Accent.TButton", background=ACCENT, foreground="#0f1220", padding=(10, 7),
                    borderwidth=0, relief="flat", font=fonts["ui_bold"], focusthickness=0)
    style.map("Accent.TButton", background=[("pressed", "#5d86d9"), ("active", ACCENT_HOVER)])
    style.configure("Tool.TMenubutton", background=BTN, foreground=FG, padding=(5, 7),
                    borderwidth=0, relief="flat", arrowcolor=MUTED)
    style.map("Tool.TMenubutton", background=[("active", BTN_HOVER)])

    # Tabs
    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", background=PANEL, foreground=MUTED, padding=(18, 8),
                    borderwidth=1, bordercolor=BG, lightcolor=PANEL, darkcolor=PANEL,
                    font=fonts["ui_bold"])
    style.map("TNotebook.Tab",
              background=[("selected", EDITOR_BG), ("active", BTN)],
              foreground=[("selected", ACCENT), ("active", FG)],
              bordercolor=[("selected", BORDER)],
              lightcolor=[("selected", EDITOR_BG), ("active", BTN)],
              darkcolor=[("selected", EDITOR_BG), ("active", BTN)])
    style.configure("TNotebook", bordercolor=BORDER, lightcolor=BG, darkcolor=BG)

    # Tables
    style.configure("Treeview", background=EDITOR_BG, fieldbackground=EDITOR_BG, foreground=FG,
                    rowheight=26, borderwidth=0, font=fonts["code"])
    style.configure("Treeview.Heading", background=PANEL, foreground=FG, relief="flat",
                    padding=(8, 6), font=fonts["ui_bold"])
    style.map("Treeview", background=[("selected", SELECTION)], foreground=[("selected", "#ffffff")])
    style.map("Treeview.Heading", background=[("active", BTN)])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])   # no outer border

    # Scrollbars
    for orient in ("Vertical", "Horizontal"):
        style.configure(f"{orient}.TScrollbar", background=BTN, troughcolor=BG, bordercolor=BG,
                        arrowcolor=MUTED, gripcount=0, relief="flat")
        style.map(f"{orient}.TScrollbar", background=[("active", BTN_HOVER)])
    return style
