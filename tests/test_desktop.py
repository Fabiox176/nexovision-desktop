"""v1 regression tests. No credentials, device traffic or writes to real profiles."""
import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QLockFile

import config
from config import Camera, Login, Vault
from tests.test_audit import FakeWorker, OLD, OTHER, FIRST, NEW
from ui import Access, Window


class Profiles(unittest.TestCase):
    def test_roundtrip_one_to_four(self):
        with tempfile.TemporaryDirectory() as folder:
            prefs = Path(folder) / "config"
            for n in range(1, 5):
                cams = [Camera(str(i), f"10.12.0.{i+1}") for i in range(n)]
                config.save(cams, prefs)
                self.assertEqual(config.load(prefs), cams)

    def test_invalid_counts_and_duplicates(self):
        for invalid in ([], [Camera("X")]*5, [OLD, OTHER, NEW, OLD], [Camera("A", enabled=False)]):
            with self.assertRaises(ValueError):
                config.validate(invalid)

    def test_disabled_slot_no_access(self):
        with self.assertRaises(ValueError):
            Camera("Oculta", OLD.ip, remember=True, enabled=False)

    def test_import_uses_previous_profile_once_without_copying_password(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            legacy = root / "TapoVision" / "cameras.json"
            previous = root / "TapoVision-Preview" / "cameras.json"
            new = root / config.PROFILE
            writer = config.save
            writer([OLD, OTHER], legacy)
            writer([NEW, OLD], previous)
            original = previous.read_bytes()
            self.assertEqual(config.previous_profile(new), previous)
            with patch("config.save", side_effect=lambda rows: writer(rows, new / "cameras.json")):
                rows, old, source = config.import_settings(previous)
            self.assertEqual(previous.read_bytes(), original)
            self.assertTrue(old[0].remember)
            self.assertFalse(any(c.remember for c in rows))
            self.assertNotEqual(source.target(0, NEW.ip), Vault().target(0, NEW.ip))
            self.assertIsNone(config.previous_profile(new))

    def test_profile_lock_prevents_second_writer(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "lock")
            one, two = QLockFile(path), QLockFile(path)
            self.assertTrue(one.tryLock(0))
            self.assertFalse(two.tryLock(0))
            one.unlock()
            self.assertTrue(two.tryLock(0))
            two.unlock()


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.vault = Mock()
        self.w = Window(None, [OLD, OTHER], self.vault, factory=FakeWorker)
        self.w.recording_vault = Mock()
        self.w.show()
        self.app.processEvents()
        save = patch("config.save")
        self.save = save.start()
        self.addCleanup(save.stop)

    def tearDown(self):
        for p in self.w.panels:
            if p.worker:
                p.worker.running = False
        for w in self.w.retiring:
            w.running = False
        self.w.retiring.clear()
        self.w.close()
        self.app.processEvents()

    def add(self, cam):
        with patch("ui.Access") as cls:
            cls.return_value.camera = cam
            cls.return_value.login = FIRST
            self.w.add_camera()
        panel = next(p for p in self.w.active() if p.cam == cam)
        panel.worker.show_frame()
        panel.tick()
        return panel

    def test_four_and_limit(self):
        self.add(NEW)
        self.add(Camera("D", "10.10.0.14"))
        self.assertEqual(self.w.grid.count(), 4)
        self.assertFalse(self.w.add.isEnabled())
        with patch("ui.Access") as dialog:
            self.w.add_camera()
            dialog.assert_not_called()

    def test_no_duplicate_in_pending_panel(self):
        with patch("ui.Access") as dialog, patch("ui.QMessageBox.warning") as warning:
            dialog.return_value.camera = NEW
            dialog.return_value.login = FIRST
            self.w.add_camera()
            self.w.add_camera()
            warning.assert_called_once()
        self.assertEqual(len(self.w.active()), 3)

    def test_remove_and_reuse_preserves_other_slot(self):
        third = self.add(NEW)
        self.w.remove(self.w.panels[0])
        self.vault.forget.assert_called_once_with(0, OLD)
        self.assertFalse(self.w.cameras[0].enabled)
        self.assertIs(self.w.panels[2], third)
        self.assertEqual(self.add(OLD).index, 0)
        self.assertEqual(third.index, 2)
        self.assertTrue(third.worker.running)

    def test_remove_during_focus(self):
        self.w.focus_panel(0)
        self.w.remove(self.w.panels[0])
        self.assertIsNone(self.w.focused)
        self.assertEqual(self.w.grid.count(), 1)
        self.w.remove(self.w.panels[1])
        self.assertEqual(self.w.grid.count(), 1)

    def test_failed_remove_preserves_credentials(self):
        self.save.side_effect = OSError()
        with patch("ui.QMessageBox.warning"):
            self.w.remove(self.w.panels[0])
        self.assertEqual(len(self.w.active()), 2)
        self.vault.forget.assert_not_called()

    def test_pause_and_resume_does_not_overlap(self):
        p = self.add(NEW)
        old = p.worker
        p.toggle_pause()
        self.assertTrue(old.cancel.is_set())
        self.assertIsNone(p.monitor.image)
        p.toggle_pause()
        self.assertIs(p.worker, old)
        old.running = False
        self.w.tick()
        self.assertIsNot(p.worker, old)
        self.assertTrue(p.worker.running)

    def test_silence_includes_hidden_cameras(self):
        p = self.add(NEW)
        p.audio.click()
        self.assertFalse(p.worker.muted)
        self.w.focus_panel(0)
        self.w.silence_all()
        self.assertTrue(p.worker.muted)

    def test_video_only_and_escape(self):
        self.w.toggle_cinema()
        self.assertTrue(self.w.header.isHidden())
        self.assertTrue(self.w.panels[1].bottom.isHidden())
        self.w.focus_panel(1)
        self.w.restore()
        self.assertFalse(self.w.panels[0].isHidden())
        self.assertFalse(self.w.panels[1].bottom.isHidden())
        self.assertTrue(self.w.header.isVisible())

    def test_import_waits_for_live_video(self):
        self.w.cameras[0] = Camera(OLD.name, OLD.ip)
        source = Mock()
        source.read.return_value = FIRST
        self.w.start_saved(([OLD, OTHER], source))
        self.w.tick()
        self.vault.write.assert_not_called()
        self.w.panels[0].worker.show_frame()
        self.w.tick()
        self.vault.write.assert_called_once_with(0, OLD, FIRST)
        source.write.assert_not_called()
        source.forget.assert_not_called()

    def test_reuse_only_same_user_and_camera(self):
        d = Access(self.w, OLD, FIRST)
        d.user.setText("dos")
        d.submit()
        self.assertFalse(d.result())
        d.user.setText(FIRST.user)
        d.name.setText("Nuevo")
        d.submit()
        self.assertIs(d.login, FIRST)

    def test_removed_worker_must_stop_before_close(self):
        p = self.add(NEW)
        worker = p.worker
        self.w.remove(p)
        self.assertFalse(self.w.close())
        self.assertTrue(worker.cancel.is_set())
        worker.running = False
        self.w.tick()
        self.assertFalse(self.w.timer.isActive())
