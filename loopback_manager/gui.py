"""Tk interface for the Windows loopback exemption list."""

import sys
import tkinter as tk
from tkinter import font, ttk

from . import TITLE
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
    cancel = ttk.Button(actions, text="取消" if confirm else "关闭", command=popup.destroy)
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
        self.status = tk.StringVar(value="正在读取系统配置…")
        self.counts = tk.StringVar()
        self.sid = tk.StringVar()
        line = font.nametofont("TkDefaultFont").metrics("linespace")
        root.minsize(36 * line, 20 * line)
        panel = ttk.Frame(root, padding=(20, 16))
        panel.pack(fill="both", expand=True)
        header = ttk.Frame(panel)
        header.pack(fill="x")
        ttk.Label(header, text=TITLE, style="Title.TLabel").pack(side="left")
        ttk.Label(header, textvariable=self.counts, style="Hint.TLabel").pack(side="right")

        bar = ttk.Frame(panel)
        bar.pack(fill="x", pady=14)
        self.save_button = ttk.Button(
            bar, text="保存更改", style="Primary.TButton", command=self.save, state="disabled"
        )
        self.save_button.pack(side="right")
        ttk.Button(bar, text="刷新", command=self.refresh).pack(side="right", padx=10)
        ttk.Label(bar, text="搜索").pack(side="left")
        self.search = ttk.Entry(bar, textvariable=self.query, width=20)
        self.search.pack(side="left", fill="x", expand=True, padx=(8, 16))
        ttk.Checkbutton(
            bar, text="仅显示已勾选", variable=self.only_enabled, command=self.render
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
        for key, title, size in (
            ("state", "豁免", 5),
            ("name", "应用名称", 16),
            ("family", "容器名称 / 包系列名", 24),
        ):
            alignment = "center" if key == "state" else "w"
            self.table.heading(key, text=title, anchor=alignment)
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
            self.status.set("更改尚未保存" if self.manager.changes else "无待保存更改")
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
            state = "☑ 已选" if active else "☐"
            self.table.insert(
                "", "end", iid=app.sid, values=(state, app.name, app.family), tags=(tag,)
            )
        if focus and self.table.exists(focus):
            self.table.selection_set(focus)
            self.table.focus(focus)
            self.table.yview_moveto(offset)
        changed = len(manager.changes)
        enabled = sum(manager.enabled(app.sid) for app in manager.apps())
        self.counts.set(f"显示 {len(rows)} 项    已勾选 {enabled} 项    待保存 {changed} 项")
        self.save_button.configure(state="normal" if changed else "disabled")

    def discard(self, action: str) -> bool:
        return not self.manager.changes or dialog(
            self.root, TITLE, f"有未保存的更改，确定放弃并{action}吗？", f"放弃并{action}"
        )

    def close(self) -> None:
        if self.discard("退出"):
            self.root.destroy()

    def refresh(self) -> None:
        if self.discard("刷新"):
            try:
                self.manager.refresh()
            except (OSError, ValueError, RuntimeError) as exc:
                self.status.set("读取失败，请重试")
                dialog(self.root, "读取失败", str(exc))
                return
            self.render()
            self.status.set("点击豁免列或按空格切换")

    def save(self) -> None:
        changes = self.manager.changes
        if not changes:
            return
        added = sum(changes.values())
        message = (
            f"新增 {added} 项，移除 {len(changes) - added} 项，包括筛选隐藏的更改。"
            "\n豁免允许应用访问本机网络服务。确认保存吗？"
        )
        lines = []
        for app in self.manager.apps():
            if app.sid in changes:
                action = "新增" if changes[app.sid] else "移除"
                lines.append(f"{action} · {app.name}  {app.family}")
        if not dialog(self.root, "确认更改", message, "保存更改", lines):
            return
        try:
            path = self.manager.save()
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            self.status.set("保存未确认，请核对")
            dialog(self.root, "保存未确认", str(exc))
            return
        self.render()
        self.status.set("已备份并验证更改" if path else "系统已是目标状态")


def run(check: bool) -> int:
    enable_dpi_scaling()
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError(f"无法启动 Tcl/Tk 界面。\n{exc}") from exc
    root.title(TITLE)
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
                print(f"应用 {len(manager.installed)} 项，系统豁免 {len(manager.config)} 项。")
            return 0
        except PermissionError:
            if sys.stderr:
                print("访问被拒绝，请使用管理员终端重试。", file=sys.stderr)
            return 5
        finally:
            root.destroy()
    window = Window(root, manager)
    follow_system(root, window.table)
    root.after(20, window.refresh)
    root.deiconify()
    root.mainloop()
    return 0
