"""Check the same help content that ships with each build."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
import language
from config import Camera, VERSION
from guide import chapters, Guide, TOPICS
from package_portable import APP_FILES, ROOT
from sources import PROFILES, route
from ui import Access


class GuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_complete_translations(self):
        for locale in ("es", "en"):
            sections = chapters(locale)
            self.assertEqual(tuple(sections), TOPICS)
            self.assertTrue(set(PROFILES).issubset(sections))
            for name in ("tapo", "hilook", "hik", "reolink", "dahua"):
                self.assertIn("https://", sections[name][1])
            self.assertEqual(sections["hilook"][0], "HiLook")

    def test_documented_routes_match_player(self):
        for locale in ("es", "en"):
            sections = chapters(locale)
            for name, channel in [("tapo", 1), ("hik", 2), ("dahua", 2), ("reolink", 2)]:
                for quality in (1, 2):
                    self.assertIn(route(name, channel, quality, ""), sections[name][1])

    def test_open_profile_and_switch_topics(self):
        for locale in ("es", "en"):
            with patch.object(language, "current", locale):
                dialog = Guide(None, "reolink")
                self.assertIn("Preview_02_sub", dialog.body.toPlainText())
                dialog.selector.setCurrentIndex(dialog.selector.findData("hilook"))
                self.assertIn("HiLook", dialog.body.toPlainText())
                self.assertIn("/Streaming/Channels/101", dialog.body.toPlainText())
                dialog.close()

    def test_form_guide_leaves_login_and_fields_untouched(self):
        form = Access(None, Camera("Demo"), None)
        form.password.setText("example")
        with patch("ui.open_guide") as show:
            for name in PROFILES:
                form.profile.setCurrentIndex(form.profile.findData(name))
                form.help_button.click()
                show.assert_called_with(form, name)
                self.assertEqual(form.password.text(), "example")
                self.assertEqual(form.result(), 0)
        form.reject()

    def test_missing_guide_graceful(self):
        with patch("guide.DOCS", Path("missing-docs")):
            dialog = Guide(None)
            self.assertTrue(dialog.selector.isHidden())
            self.assertTrue(dialog.body.toPlainText())
            dialog.close()

    def test_files_packaged_and_consistent(self):
        for name in ("guide.py", "docs/camaras.md", "docs/cameras.md"):
            self.assertIn(name, APP_FILES)
            self.assertTrue((ROOT / name).is_file())
        for name in ("Launcher.cs", "setup.nsi", "README.md", "LEEME.txt"):
            self.assertIn(VERSION, (ROOT / name).read_text(encoding="utf-8"))
