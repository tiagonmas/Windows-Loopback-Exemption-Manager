import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from loopback_manager.model import App, Manager


class MemoryBackend:
    def __init__(self):
        self.config = {"sid1": 7, "orphan": 8}
        self.writes = []

    def applications(self):
        return [
            App("sid1", "Files", "Example.Files"),
            App("sid2", "音乐", "Example.Player"),
            App("sid2", "音乐", "Example.Player"),
        ]

    def read(self):
        return self.config.copy()

    def write(self, config):
        self.writes.append(config)
        self.config = config.copy()


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("loopback_manager.i18n.language", "zh"))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.backend = MemoryBackend()
        self.manager = Manager(self.backend, self.directory)
        self.manager.refresh()

    def test_filters_use_pending_state_and_unique_sids(self):
        manager = self.manager
        self.assertEqual(len(manager.apps()), 3)
        self.assertEqual(manager.filtered("音乐"), manager.filtered(" pLaYer "))
        self.assertEqual(manager.filtered("SID2")[0].name, "音乐")
        self.assertEqual(manager.filtered("orphan")[0].name, "未匹配应用")
        manager.toggle("sid1")
        manager.toggle("sid2")
        enabled = manager.filtered(enabled_only=True)
        self.assertEqual([app.sid for app in enabled], ["sid2", "orphan"])
        self.assertEqual(manager.filtered("Files", True), [])
        with self.assertRaises(ValueError):
            manager.toggle("unknown")

    def test_toggle_back_is_a_noop(self):
        self.manager.toggle("sid1")
        self.manager.toggle("sid1")
        self.assertFalse(self.manager.changes)
        self.assertIsNone(self.manager.save())
        self.assertFalse(self.backend.writes)
        self.assertFalse(list(self.directory.iterdir()))

    def test_save_merges_new_changes_and_backs_up_live_values(self):
        self.manager.toggle("sid2")
        self.backend.config["external"] = 4
        del self.backend.config["sid1"]
        path = self.manager.save()
        self.assertEqual(json.loads(path.read_text())["exemptions"], {"orphan": 8, "external": 4})
        self.assertEqual(self.backend.writes, [{"orphan": 8, "external": 4, "sid2": 0}])
        self.assertFalse(self.manager.changes)
        self.assertFalse(self.manager.enabled("sid1"))
        self.assertTrue(self.manager.enabled("external"))

    def test_can_remove_last_and_unmatched_entry_explicitly(self):
        self.manager.toggle("sid1")
        self.manager.toggle("orphan")
        self.manager.save()
        self.assertEqual(self.backend.writes, [{}])
        self.assertFalse(self.manager.filtered("orphan"))

    def test_already_applied_externally_skips_write(self):
        self.manager.toggle("sid2")
        self.backend.config["sid2"] = 42
        self.assertIsNone(self.manager.save())
        self.assertEqual(self.manager.config["sid2"], 42)
        self.assertFalse(self.backend.writes)
        self.assertFalse(self.manager.changes)

    def test_failed_backup_blocks_write(self):
        self.manager.toggle("sid1")
        self.manager.backup_dir = self.directory / "file"
        self.manager.backup_dir.touch()
        with self.assertRaises(OSError):
            self.manager.save()
        self.assertFalse(self.backend.writes)
        self.assertEqual(self.manager.changes, {"sid1": False})

    def test_conflict_during_backup_blocks_write(self):
        self.manager.toggle("sid2")
        self.backend.read = Mock(side_effect=[self.backend.config, {}])
        with self.assertRaisesRegex(RuntimeError, "停止写入"):
            self.manager.save()
        self.assertFalse(self.backend.writes)
        self.assertTrue(self.manager.changes)

    def test_read_errors_preserve_pending_changes_and_snapshot(self):
        self.manager.toggle("sid2")
        self.backend.applications = Mock(return_value=[])
        self.backend.read = Mock(side_effect=PermissionError)
        for action in (self.manager.refresh, self.manager.save):
            with self.assertRaises(PermissionError):
                action()
            self.assertIn("sid1", self.manager.installed)
            self.assertTrue(self.manager.changes)
        self.assertFalse(self.backend.writes)

    def test_failed_write_and_mismatched_readback_are_retryable(self):
        self.manager.toggle("sid2")
        self.backend.write = Mock(side_effect=PermissionError)
        with self.assertRaises(PermissionError):
            self.manager.save()
        self.backend.write = Mock()
        with self.assertRaisesRegex(RuntimeError, "回读不一致"):
            self.manager.save()
        self.assertTrue(self.manager.changes)
        self.assertEqual(len(list(self.directory.glob("*.json"))), 2)
