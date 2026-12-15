import unittest
from string import Formatter
from unittest.mock import patch

from loopback_manager import i18n


class LanguageTests(unittest.TestCase):
    def test_windows_ui_language_and_fallback(self):
        with (
            patch.object(i18n.sys, "platform", "win32"),
            patch.object(i18n.ctypes, "WinDLL", create=True) as dll,
        ):
            get_language = dll.return_value.GetUserDefaultUILanguage
            for lang_id in (0x0804, 0x0404, 0x0C04, 0x1004, 0x1404):
                get_language.return_value = lang_id
                self.assertEqual(i18n.system_language(), "zh")
            for lang_id in (0x0409, 0x0809, 0x0411, 0):
                get_language.return_value = lang_id
                self.assertEqual(i18n.system_language(), "en")
            get_language.side_effect = OSError()
            self.assertEqual(i18n.system_language(), "en")

    def test_message_placeholders_match(self):
        def fields(text):
            return sorted(key for _, key, _, _ in Formatter().parse(text) if key)

        for key, (english, chinese) in i18n.MESSAGES.items():
            with self.subTest(key=key):
                self.assertTrue(english and chinese)
                self.assertEqual(fields(english), fields(chinese))
                self.assertNotRegex(english, r"[\u4e00-\u9fff]")
