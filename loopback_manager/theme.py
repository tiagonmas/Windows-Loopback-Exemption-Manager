"""Shared Tk palette, including modal dialogs and Win32 title bars."""

import tkinter as tk
from tkinter import font, ttk

from .windows import dark_mode, set_dark_caption


def configure(root: tk.Tk) -> None:
    family = "Microsoft YaHei UI" if "Microsoft YaHei UI" in font.families(root) else "Segoe UI"
    for name in ("TkDefaultFont", "TkTextFont", "TkHeadingFont"):
        font.nametofont(name).configure(family=family, size=10)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Title.TLabel", font=(family, 17, "bold"))
    style.configure("Treeview", rowheight=font.nametofont("TkDefaultFont").metrics("linespace") * 2)
    style.configure("Treeview.Heading", padding=7, relief="flat")
    style.configure("TButton", padding=(14, 7), relief="flat")
    style.configure("TEntry", padding=6)


def apply(root: tk.Tk, dark: bool, table: ttk.Treeview | None = None) -> None:
    if dark:
        bg, panel, header = "#171c24", "#212933", "#2c3745"
        text, muted, border = "#eef3fb", "#b8c6d9", "#465569"
        accent, hover, selected = "#8bc7ff", "#354359", "#254b74"
        pending, warning = "#47371f", "#ffd88e"
    else:
        bg, panel, header = "#f4f6fa", "#ffffff", "#e7edf6"
        text, muted, border = "#192c44", "#52657c", "#c3cfde"
        accent, hover, selected = "#075eb8", "#e3edf9", "#dbeaff"
        pending, warning = "#fff3d5", "#81440b"

    root.configure(background=bg)
    style = ttk.Style(root)
    style.configure(
        ".",
        background=bg,
        foreground=text,
        font="TkDefaultFont",
        bordercolor=border,
        lightcolor=bg,
        darkcolor=bg,
        troughcolor=bg,
        arrowcolor=text,
        selectbackground=selected,
        selectforeground=text,
    )
    style.map(
        ".",
        background=[("active", bg)],
        selectbackground=[("!focus", selected)],
        selectforeground=[("!focus", text)],
    )
    style.configure("Hint.TLabel", foreground=muted)
    style.configure("TButton", background=panel, lightcolor=panel, darkcolor=panel)
    style.map("TButton", background=[("pressed", selected), ("active", hover)])
    style.configure("Primary.TButton", background="#075eb8", foreground="white", bordercolor=accent)
    style.map(
        "Primary.TButton",
        background=[("disabled", header), ("active", "#034a96")],
        bordercolor=[("disabled", border)],
        foreground=[("disabled", muted), ("!disabled", "white")],
    )
    style.configure("TEntry", fieldbackground=panel, insertcolor=text)
    style.map("TEntry", background=[("readonly", panel)], bordercolor=[("focus", accent)])
    style.configure("TCheckbutton", indicatorbackground=panel, indicatorforeground=accent)
    style.map("TCheckbutton", indicatorbackground=[("pressed", selected), ("active", hover)])
    style.configure("Treeview", background=panel, fieldbackground=panel)
    style.configure("Treeview.Heading", background=header)
    style.map("Treeview", background=[("selected", selected)], foreground=[("selected", text)])
    style.configure("TScrollbar", background=border, lightcolor=border, darkcolor=border)
    style.map("TScrollbar", background=[("active", muted)])
    if table is not None:
        table.tag_configure("enabled", foreground=accent)
        table.tag_configure("pending", background=pending, foreground=warning)
    for widget in [root, *root.winfo_children()]:
        if isinstance(widget, (tk.Tk, tk.Toplevel)):
            set_dark_caption(widget.winfo_id(), dark)


def follow_system(root: tk.Tk, table: ttk.Treeview | None = None) -> None:
    last = None

    def sync():
        nonlocal last
        dark = dark_mode()
        if dark != last:
            apply(root, dark, table)
            last = dark
        root.after(1500, sync)

    def on_map(event):
        if isinstance(event.widget, (tk.Tk, tk.Toplevel)):
            set_dark_caption(event.widget.winfo_id(), bool(last))

    root.bind_all("<Map>", on_map, add="+")
    sync()
