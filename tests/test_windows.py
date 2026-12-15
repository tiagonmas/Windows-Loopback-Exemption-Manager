import ctypes as ct
import sys
import unittest
from unittest.mock import Mock, patch

from loopback_manager.windows import AppContainer, SidAndAttributes, WindowsBackend


@unittest.skipUnless(sys.platform == "win32", "Windows API required")
class WindowsTests(unittest.TestCase):
    def setUp(self):
        self.api = WindowsBackend()
        # Never invoke the real NetworkIsolationSetAppContainerConfig in tests.
        self.api._set = Mock(return_value=0)

    def test_abi_sizes(self):
        x64 = ct.sizeof(ct.c_void_p) == 8
        self.assertEqual(ct.sizeof(AppContainer), 88 if x64 else 44)
        self.assertEqual(ct.sizeof(SidAndAttributes), 16 if x64 else 8)

    def test_write_marshals_real_sids_and_attributes(self):
        data = {"S-1-15-2-101": 4, "S-1-15-2-202": 0}

        def inspect(count, entries):
            actual = {
                self.api._sid_text(entries[i].sid): entries[i].attributes for i in range(count)
            }
            self.assertEqual(actual, data)
            return 0

        self.api._set.side_effect = inspect
        self.api.write(data)
        self.api._set.assert_called_once()

    def test_failed_conversion_frees_previous_sid(self):
        with patch.object(self.api, "_local_free", wraps=self.api._local_free) as free:
            with self.assertRaises(OSError):
                self.api.write({"S-1-15-2-101": 0, "invalid": 0})
            free.assert_called_once()
        self.api._set.assert_not_called()

    def test_empty_list_and_access_denied(self):
        self.api._set.return_value = 5
        with self.assertRaises(PermissionError):
            self.api.write({})
        self.assertEqual(self.api._set.call_args.args[0], 0)

    def test_name_fallback(self):
        self.assertEqual(self.api._display_name("日历", ""), "日历")
        self.assertEqual(self.api._display_name("ms-resource:Title", ""), "")
        self.api._load_string = Mock(return_value=-1)
        self.assertEqual(self.api._display_name("ms-resource:Title", "Package"), "")
        self.assertEqual(self.api._load_string.call_args.args[0], "@{Package?ms-resource:Title}")

    def test_theme_preference_and_missing_setting(self):
        from loopback_manager.windows import dark_mode

        with patch("winreg.OpenKey"), patch("winreg.QueryValueEx") as read:
            read.side_effect = [(0, 4), (1, 4), FileNotFoundError()]
            self.assertTrue(dark_mode())
            self.assertFalse(dark_mode())
            self.assertFalse(dark_mode())

    def test_restart_uses_isolated_entry_and_no_user_arguments(self):
        from loopback_manager.windows import restart_as_admin

        with (
            patch("loopback_manager.windows._dll") as dll,
            patch.object(sys, "argv", ["program", "--check"]),
        ):
            execute = dll.return_value.ShellExecuteW
            execute.return_value = 42
            restart_as_admin()
            arguments = execute.call_args.args
            self.assertEqual(arguments[1:3], ("runas", sys.executable))
            self.assertTrue(arguments[3].startswith("-I "))
            self.assertIn("__main__.py", arguments[3])
            self.assertNotIn("--check", arguments[3])
            execute.return_value = 5
            with self.assertRaises(OSError):
                restart_as_admin()

    @patch("loopback_manager.windows.is_admin", return_value=False)
    @patch("loopback_manager.windows.restart_as_admin")
    @patch("loopback_manager.gui.run")
    def test_source_startup_requests_uac_once_and_handles_cancel(self, run, restart, admin):
        from loopback_manager.__main__ import main

        with patch.object(sys, "argv", ["program"]):
            self.assertEqual(main(), 0)
            restart.assert_called_once_with()
            restart.side_effect = ct.WinError(1223)
            self.assertEqual(main(), 0)
            self.assertEqual(restart.call_count, 2)
            run.assert_not_called()

    @patch("loopback_manager.windows.restart_as_admin")
    @patch("loopback_manager.gui.run", return_value=0)
    def test_check_and_elevated_start_do_not_request_uac(self, run, restart):
        from loopback_manager.__main__ import main

        with patch.object(sys, "argv", ["program", "--check"]):
            self.assertEqual(main(), 0)
            run.assert_called_once_with(True)
        with (
            patch.object(sys, "argv", ["program"]),
            patch("loopback_manager.windows.is_admin", return_value=True),
        ):
            self.assertEqual(main(), 0)
            run.assert_called_with(False)
        restart.assert_not_called()
