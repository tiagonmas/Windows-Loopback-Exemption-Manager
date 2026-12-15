import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from loopback_manager.model import Manager
from tests.test_model import MemoryBackend


@unittest.skipUnless(sys.platform == "win32", "Windows desktop required")
class WindowTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk

        from loopback_manager.gui import Window, configure

        self.enterContext(patch("loopback_manager.i18n.language", "zh"))
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        configure(self.root)
        self.backend = MemoryBackend()
        self.manager = Manager(self.backend)
        self.window = Window(self.root, self.manager)
        self.window.refresh()

    def test_filter_selection_and_undo(self):
        window = self.window
        self.assertEqual(len(window.table.get_children()), 3)
        window.toggle("sid2")
        self.root.update()
        self.assertEqual(window.sid.get(), "sid2")
        window.only_enabled.set(True)
        window.query.set("Player")
        self.assertEqual(window.table.get_children(), ("sid2",))
        self.assertTrue(window.save_button.instate(["!disabled"]))
        window.toggle("sid2")
        self.assertFalse(window.table.get_children())
        self.assertTrue(window.save_button.instate(["disabled"]))

    @patch("loopback_manager.gui.dialog", return_value=False)
    def test_language_follows_windows_without_reloading_pending_edits(self, prompt):
        window = self.window
        window.query.set("Player")
        window.toggle("sid2")
        with (
            patch("loopback_manager.i18n.system_language", side_effect=["en", "zh"]),
            patch.object(self.root, "after") as schedule,
        ):
            window.follow_language()
            self.assertIn("AppContainer", self.root.title())
            self.assertEqual(window.table.heading("name", "text"), "App name")
            self.assertEqual(window.labels["save"].get(), "Save changes")
            self.assertEqual(window.status.get(), "Unsaved changes")
            self.assertEqual(self.manager.filtered("orphan")[0].name, "Unmatched app")
            window.save()
            self.assertEqual(prompt.call_args.args[1], "Review changes")
            self.assertIn("Add 1", prompt.call_args.args[2])
            schedule.call_args.args[1]()
            self.assertEqual(window.table.heading("name", "text"), "应用名称")
            self.assertEqual(window.status.get(), "更改尚未保存")
        self.assertEqual(window.query.get(), "Player")
        self.assertEqual(window.table.selection(), ("sid2",))
        self.assertEqual(self.manager.changes, {"sid2": True})
        self.assertFalse(self.backend.writes)

    def test_theme_change_keeps_filter_selection_and_pending_changes(self):
        from tkinter import ttk

        from loopback_manager.theme import follow_system

        window = self.window
        window.query.set("Player")
        window.toggle("sid2")
        style = ttk.Style(self.root)
        with (
            patch("loopback_manager.theme.dark_mode", side_effect=[True, False]),
            patch.object(self.root, "after") as schedule,
        ):
            follow_system(self.root, window.table)
            dark = style.lookup("Treeview", "background")
            sync = schedule.call_args.args[1]
            sync()
            self.assertNotEqual(dark, style.lookup("Treeview", "background"))
        self.assertEqual(window.query.get(), "Player")
        self.assertEqual(window.table.selection(), ("sid2",))
        self.assertEqual(self.manager.changes, {"sid2": True})

    def test_review_dialog_can_cancel_many_changes(self):
        import tkinter as tk

        from loopback_manager.gui import dialog
        from loopback_manager.theme import apply

        def cancel():
            for widget in self.root.winfo_children():
                if isinstance(widget, tk.Toplevel):
                    widget.destroy()

        apply(self.root, True, self.window.table)
        self.root.after(100, cancel)
        self.assertFalse(dialog(self.root, "确认", "测试", "保存", ["示例" * 60] * 20))

    @patch("loopback_manager.gui.dialog", return_value=True)
    def test_confirm_saves_hidden_change_and_disables_save(self, confirm):
        with tempfile.TemporaryDirectory() as directory:
            self.manager.backup_dir = Path(directory)
            self.window.toggle("sid2")
            self.window.query.set("Files")
            self.window.save_button.invoke()
            confirm.assert_called_once()
            self.assertEqual(self.backend.config, {"sid1": 7, "orphan": 8, "sid2": 0})
            self.assertEqual(len(list(Path(directory).glob("*.json"))), 1)
            self.assertTrue(self.window.save_button.instate(["disabled"]))
            self.assertEqual(self.window.query.get(), "Files")

    @patch("loopback_manager.gui.dialog", return_value=False)
    def test_decline_save_refresh_and_exit(self, confirm):
        self.window.toggle("orphan")
        self.window.query.set("Player")
        self.window.save()
        self.assertIn("未匹配应用", confirm.call_args.args[4][0])
        self.window.refresh()
        self.window.close()
        self.assertEqual(confirm.call_count, 3)
        self.assertTrue(self.root.winfo_exists())
        self.assertTrue(self.manager.changes)
        self.assertFalse(self.backend.writes)
