"""Tk interface for the Windows loopback exemption list."""

import sys
import tkinter as tk
from tkinter import font, ttk

from . import i18n
from .i18n import tr
from .model import Manager
from .theme import apply, configure, follow_system
from .windows import WindowsBackend, dark_mode, enable_dpi_scaling


def dialog(root: tk.Tk, title: str, message: str, confirm: str = "", changes=()) -> bool:
    """Keep prompts themed and show every requested change, including filtered rows."""
    popup = tk.Toplevel(root)
    popup.withdraw()
    popup.title(title)
    popup.transient(root)
    panel = ttk.Frame(popup, padding=20)
    panel.pack(fill="both", expand=True)
    line = font.nametofont("TkDefaultFont").metrics("linespace")
    ttk.Label(panel, text=message, wraplength=30 * line).pack(anchor="w")
    if changes:
        frame = ttk.Frame(panel)
        frame.pack(fill="both", expand=True, pady=(12, 0))
        rows = ttk.Treeview(frame, show="tree", height=min(7, len(changes)))
        rows.column("#0", width=30 * line)
        scrollbar = ttk.Scrollbar(frame, command=rows.yview)
        rows.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=rows.xview)
        horizontal.pack(side="bottom", fill="x")
        rows.configure(xscrollcommand=horizontal.set)
        rows.pack(fill="both", expand=True)
        for item in changes:
            rows.insert("", "end", text=item)
        measure = font.nametofont("TkDefaultFont").measure
        rows.column("#0", minwidth=max(map(measure, changes)) + 2 * line)
    actions = ttk.Frame(panel)
    actions.pack(fill="x", pady=(18, 0))
    accepted = False

    def accept():
        nonlocal accepted
        accepted = True
        popup.destroy()

    if confirm:
        ttk.Button(actions, text=confirm, command=accept, style="Primary.TButton").pack(
            side="right"
        )
    cancel = ttk.Button(actions, text=tr("cancel" if confirm else "close"), command=popup.destroy)
    cancel.pack(side="right", padx=8)
    popup.bind("<Escape>", lambda _: popup.destroy())
    popup.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - popup.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - popup.winfo_reqheight()) // 2
    popup.geometry(f"+{x}+{y}")
    popup.deiconify()
    popup.grab_set()
    cancel.focus_set()
    popup.wait_window()
    return accepted


class Window:
    def __init__(self, root: tk.Tk, manager: Manager):
        self.root = root
        self.manager = manager
        self.query = tk.StringVar()
        self.only_enabled = tk.BooleanVar()
        self.status_key = "loading"
        self.status = tk.StringVar(value=tr(self.status_key))
        self.labels = {
            key: tk.StringVar(value=tr(key))
            for key in ("title", "save", "refresh", "search", "only_checked")
        }
        root.title(tr("title"))
        self.counts = tk.StringVar()
        self.sid = tk.StringVar()
        line = font.nametofont("TkDefaultFont").metrics("linespace")
        root.minsize(41 * line, 20 * line)
        panel = ttk.Frame(root, padding=(20, 16))
        panel.pack(fill="both", expand=True)
        header = ttk.Frame(panel)
        header.pack(fill="x")
        ttk.Label(header, textvariable=self.labels["title"], style="Title.TLabel").pack(side="left")
        ttk.Label(header, textvariable=self.counts, style="Hint.TLabel").pack(side="right")

        bar = ttk.Frame(panel)
        bar.pack(fill="x", pady=14)
        self.save_button = ttk.Button(
            bar,
            textvariable=self.labels["save"],
            style="Primary.TButton",
            command=self.save,
            state="disabled",
        )
        self.save_button.pack(side="right")
        ttk.Button(bar, textvariable=self.labels["refresh"], command=self.refresh).pack(
            side="right", padx=10
        )
        ttk.Label(bar, textvariable=self.labels["search"]).pack(side="left")
        self.search = ttk.Entry(bar, textvariable=self.query, width=20)
        self.search.pack(side="left", fill="x", expand=True, padx=(8, 16))
        ttk.Checkbutton(
            bar,
            textvariable=self.labels["only_checked"],
            variable=self.only_enabled,
            command=self.render,
        ).pack(side="left")

        bottom = ttk.Frame(panel)
        bottom.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Label(bottom, text="SID").pack(side="left")
        ttk.Entry(bottom, textvariable=self.sid, state="readonly").pack(
            side="left", fill="x", expand=True, padx=8
        )
        ttk.Label(bottom, textvariable=self.status, style="Hint.TLabel").pack(side="right")
        self.table = ttk.Treeview(
            panel,
            columns=("state", "name", "family"),
            show="headings",
            selectmode="browse",
            height=12,
        )
        for key, size in (("state", 5), ("name", 16), ("family", 24)):
            alignment = "center" if key == "state" else "w"
            self.table.heading(key, text=tr(key), anchor=alignment)
            self.table.column(key, width=size * line, stretch=key != "state", anchor=alignment)
        for direction, side, fill in (("vertical", "right", "y"), ("horizontal", "bottom", "x")):
            axis = "y" if direction == "vertical" else "x"
            scroll = ttk.Scrollbar(
                panel, orient=direction, command=getattr(self.table, axis + "view")
            )
            self.table.configure(**{axis + "scrollcommand": scroll.set})
            scroll.pack(side=side, fill=fill)
        self.table.pack(fill="both", expand=True)
        self.query.trace_add("write", lambda *_: self.render())
        self.table.bind("<<TreeviewSelect>>", self.selected)
        self.table.bind("<Button-1>", self.click)
        self.table.bind("<space>", lambda _: self.toggle(self.table.focus()))
        root.bind("<Control-f>", lambda _: self.search.focus_set())
        root.bind("<Control-s>", lambda _: self.save())
        root.bind("<F5>", lambda _: self.refresh())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.search.focus_set()

    def set_status(self, key: str) -> None:
        self.status_key = key
        self.status.set(tr(key))

    def follow_language(self) -> None:
        """Keep edits and selection intact, and leave an open modal in one language."""
        language = i18n.system_language()
        if language != i18n.language and self.root.grab_current() is None:
            i18n.language = language
            self.root.title(tr("title"))
            for key, label in self.labels.items():
                label.set(tr(key))
            for column in self.table["columns"]:
                self.table.heading(column, text=tr(column))
            self.set_status(self.status_key)
            self.render()
        self.root.after(1500, self.follow_language)

    def selected(self, _event):
        selection = self.table.selection()
        self.sid.set(selection[0] if selection else "")

    def click(self, event):
        if self.table.identify_column(event.x) == "#1":
            sid = self.table.identify_row(event.y)
            if sid:
                self.table.focus_set()
                return self.toggle(sid)

    def toggle(self, sid: str):
        if sid and self.table.exists(sid):
            self.manager.toggle(sid)
            self.render(sid)
            self.set_status("pending" if self.manager.changes else "clean")
        return "break"

    def render(self, focus: str = "") -> None:
        manager = self.manager
        rows = manager.filtered(self.query.get(), self.only_enabled.get())
        focus = focus or self.table.focus()
        offset = self.table.yview()[0]
        self.table.delete(*self.table.get_children())
        self.sid.set("")
        for app in rows:
            active = manager.enabled(app.sid)
            pending = app.sid in manager.changes
            tag = "pending" if pending else ("enabled" if active else "normal")
            state = tr("checked") if active else "☐"
            self.table.insert(
                "", "end", iid=app.sid, values=(state, app.name, app.family), tags=(tag,)
            )
        if focus and self.table.exists(focus):
            self.table.selection_set(focus)
            self.table.focus(focus)
            self.table.yview_moveto(offset)
        changed = len(manager.changes)
        enabled = sum(manager.enabled(app.sid) for app in manager.apps())
        self.counts.set(tr("counts", shown=len(rows), enabled=enabled, changed=changed))
        self.save_button.configure(state="normal" if changed else "disabled")

    def discard(self, action: str) -> bool:
        return not self.manager.changes or dialog(
            self.root, tr("title"), tr(f"{action}_prompt"), tr(f"{action}_confirm")
        )

    def close(self) -> None:
        if self.discard("quit"):
            self.root.destroy()

    def refresh(self) -> None:
        if self.discard("refresh"):
            try:
                self.manager.refresh()
            except (OSError, ValueError, RuntimeError) as exc:
                self.set_status("retry")
                dialog(self.root, tr("read_failed"), str(exc))
                return
            self.render()
            self.set_status("hint")

    def save(self) -> None:
        changes = self.manager.changes
        if not changes:
            return
        added = sum(changes.values())
        message = tr("summary", added=added, removed=len(changes) - added)
        lines = []
        for app in self.manager.apps():
            if app.sid in changes:
                action = tr("add" if changes[app.sid] else "remove")
                lines.append(f"{action} · {app.name}  {app.family}")
        if not dialog(self.root, tr("review"), message, tr("save"), lines):
            return
        try:
            path = self.manager.save()
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            self.set_status("review_failed")
            dialog(self.root, tr("unverified"), str(exc))
            return
        self.render()
        self.set_status("saved" if path else "unchanged")


def run(check: bool) -> int:
    enable_dpi_scaling()
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError(tr("tk_failed", error=exc)) from exc
    root.withdraw()
    configure(root)
    manager = Manager(WindowsBackend())
    if check:
        try:
            window = Window(root, manager)
            apply(root, dark_mode(), window.table)
            manager.refresh()
            window.render()
            root.update_idletasks()
            if sys.stdout:
                print(
                    tr("check_result", apps=len(manager.installed), exemptions=len(manager.config))
                )
            return 0
        except PermissionError:
            if sys.stderr:
                print(tr("denied"), file=sys.stderr)
            return 5
        finally:
            root.destroy()
    window = Window(root, manager)
    window.follow_language()
    follow_system(root, window.table)
    root.after(20, window.refresh)
    root.deiconify()
    root.mainloop()
    return 0
