"""Regression coverage for settings, decoder lifecycle and panel isolation."""
import ctypes
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, PropertyMock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

import config
from config import Camera, Login, persist_verified
from playback import Stream, Surface
from package_portable import APP_FILES, copy_app
from ui import Window

OLD = Camera("A", "10.10.0.11", remember=True)
NEW = Camera("C", "10.10.0.13", remember=True)
OTHER = Camera("B", "10.10.0.12")
FIRST = Login("demoA", "sintetica-a")
SECOND = Login("demoB", "sintetica-b")


class Persistence(unittest.TestCase):
    def setUp(self):
        self.cams = [OLD, OTHER]
        self.vault = Mock()
        self.vault.read.return_value = None
        save = patch("config.save")
        self.save = save.start()
        self.addCleanup(save.stop)

    def commit(self, new=NEW):
        return persist_verified(self.cams, 0, new, SECOND, self.vault)

    def test_write_failure_leaves_old_target_untouched(self):
        self.vault.write.side_effect = RuntimeError(SECOND.password)
        warning = self.commit()
        self.assertNotIn(SECOND.password, warning)
        self.vault.forget.assert_not_called()
        self.save.assert_not_called()
        self.assertIs(self.cams[0], OLD)

    def test_disk_failure_removes_only_new_target(self):
        self.save.side_effect = OSError()
        self.assertTrue(self.commit())
        self.vault.forget.assert_called_once_with(0, NEW)
        self.assertIs(self.cams[0], OLD)

    def test_same_ip_disk_failure_restores_previous_login(self):
        self.vault.read.return_value = FIRST
        self.save.side_effect = PermissionError()
        self.assertTrue(self.commit(OLD))
        self.assertEqual(self.vault.write.call_count, 2)
        self.vault.write.assert_called_with(0, OLD, FIRST)
        self.vault.forget.assert_not_called()

    def test_rollback_warning_omits_secret(self):
        self.save.side_effect = OSError()
        self.vault.forget.side_effect = RuntimeError(SECOND.password)
        warning = self.commit()
        self.assertIn("restauración", warning)
        self.assertNotIn(SECOND.password, warning)

    def test_old_target_retired_after_save(self):
        order = []
        self.vault.write.side_effect = lambda *a: order.append("write")
        self.save.side_effect = lambda *a: order.append("save")
        self.vault.forget.side_effect = lambda *a: order.append("forget")
        self.assertIsNone(self.commit())
        self.assertEqual(order, ["write", "save", "forget"])
        self.assertEqual(self.cams, [NEW, OTHER])

    def test_unchecking_remember_keeps_old_on_disk_failure(self):
        self.save.side_effect = OSError()
        self.assertTrue(self.commit(Camera("A", OLD.ip)))
        self.vault.forget.assert_not_called()
        self.vault.write.assert_not_called()

    def test_deletion_warning_still_keeps_new_preferences(self):
        self.vault.forget.side_effect = OSError()
        self.assertIn("anterior", self.commit())
        self.assertIs(self.cams[0], NEW)


class Preferences(unittest.TestCase):
    def test_duplicate_hosts_in_seed_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            seed = Path(tmp) / "seed"
            seed.write_text(json.dumps([dict(name="x", ip=OLD.ip)] * 2))
            with self.assertRaises(ValueError):
                config.load(Path(tmp) / "prefs", seed)

    def test_reject_accidental_login_in_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prefs"
            with self.assertRaises(ValueError):
                config.save([FIRST, OTHER], path)
            self.assertFalse(path.exists())

    def test_temp_cleanup_and_old_file_on_replace_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prefs"
            config.save([OLD, OTHER], path)
            with patch.object(Path, "replace", side_effect=OSError()), self.assertRaises(OSError):
                config.save([NEW, OTHER], path)
            self.assertEqual(config.load(path), [OLD, OTHER])
            self.assertEqual(list(Path(tmp).iterdir()), [path])


class Distribution(unittest.TestCase):
    def test_allowlist_excludes_untracked_media_and_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, out = Path(tmp) / "src", Path(tmp) / "out"
            for name in (*APP_FILES, "tests/clip.mp4", "tests/cameras.json", "inicio.local.json",
                         "licenses/sample.env", "tests/unknown.py", "docs/camera.png"):
                f = root / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("demo")
            copy_app(root, out)
            copied = {f.relative_to(out).as_posix() for f in out.rglob("*") if f.is_file()}
            self.assertEqual(copied, set(APP_FILES))
            self.assertFalse(any(n.endswith((".mp4", ".env", ".json")) for n in copied))
            self.assertNotIn("tests/unknown.py", copied)


class FakeWorker:
    def __init__(self, vlc, camera, login):
        self.camera, self.login = camera, login
        self.view = ("Conectando", None)
        self.cancel = threading.Event()
        self.running = False

    def start(self):
        self.running = True

    def is_alive(self):
        return self.running

    def show_frame(self):
        image = QImage(8, 8, QImage.Format.Format_RGB32)
        image.fill(0)
        self.view = ("En vivo", image)


class PanelFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.vault = Mock()
        self.w = Window(None, [OLD, OTHER], vault=self.vault, factory=FakeWorker)
        self.w.recording_vault = Mock()
        self.panel = self.w.panels[0]
        save = patch("config.save")
        self.save = save.start()
        self.addCleanup(save.stop)

    def tearDown(self):
        for panel in self.w.panels:
            if panel.worker:
                panel.worker.running = False
        self.w.close()
        self.app.processEvents()

    def edit(self, panel, camera):
        with patch("ui.Access") as dialog:
            dialog.return_value.camera = camera
            dialog.return_value.login = SECOND
            panel.configure()

    def test_no_video_no_persistence(self):
        self.edit(self.panel, NEW)
        for view in [("Conectando", None), ("En vivo", QImage()), ("Sin señal", None)]:
            self.panel.worker.view = view
            self.panel.tick()
        self.assertEqual(self.vault.mock_calls, [])
        self.save.assert_not_called()
        self.assertIs(self.w.cameras[0], OLD)

    def test_new_frame_only_once(self):
        self.edit(self.panel, NEW)
        self.panel.worker.show_frame()
        self.panel.tick()
        self.panel.tick()
        self.vault.write.assert_called_once_with(0, NEW, SECOND)
        self.save.assert_called_once_with([NEW, OTHER])

    def test_pending_worker_cannot_confirm_replacement(self):
        self.panel.login = FIRST
        self.panel.restart()
        old_worker = self.panel.worker
        old_worker.show_frame()
        self.edit(self.panel, NEW)
        self.panel.tick()
        self.assertTrue(old_worker.cancel.is_set())
        old_worker.running = False
        self.panel.tick()
        self.save.assert_not_called()
        self.panel.worker.show_frame()
        self.panel.tick()
        self.save.assert_called_once_with([NEW, OTHER])

    def test_panels_save_independently(self):
        self.edit(self.panel, NEW)
        right = self.w.panels[1]
        self.edit(right, OTHER)
        right.worker.show_frame()
        self.w.tick()
        self.save.assert_called_once_with([OLD, OTHER])
        self.vault.write.assert_not_called()

    def test_close_cancels_queued_restart(self):
        self.edit(self.panel, NEW)
        worker = self.panel.worker
        worker.show_frame()
        self.panel.restart()
        self.w.close()
        self.assertTrue(worker.cancel.is_set())
        worker.running = False
        self.w.tick()
        self.assertIs(self.panel.worker, worker)
        self.assertFalse(self.w.timer.isActive())
        self.save.assert_not_called()


class Lifecycle(unittest.TestCase):
    def test_aligned_frame_is_independent(self):
        vlc = Mock()
        for name in ("VideoLockCb", "VideoUnlockCb", "VideoDisplayCb"):
            setattr(vlc.CallbackDecorators, name, lambda cb: cb)
        surface = Surface(vlc, Mock(), (8, 8))
        lock, unlock, _ = surface.callbacks
        planes = (ctypes.c_void_p * 1)()
        lock(None, planes)
        self.assertEqual(planes[0] % 32, 0)
        ctypes.memset(planes[0], 255, 256)
        unlock(None, None, planes)
        first = surface.latest[1]
        ctypes.memset(planes[0], 0, 256)
        unlock(None, None, planes)
        self.assertEqual(first.pixelColor(0, 0).red(), 255)
        self.assertEqual(surface.latest[1].pixelColor(0, 0).red(), 0)

    def test_release_even_if_stop_raises(self):
        vlc = Mock()
        engine = vlc.Instance.return_value
        p = engine.media_player_new.return_value
        p.stop.side_effect = OSError()
        p.play.return_value = -1
        with patch("playback.Surface"), self.assertRaises(OSError):
            Stream(vlc, OLD, FIRST).play()
        engine.media_new_location.return_value.release.assert_called_once()
        p.release.assert_called_once()
        engine.release.assert_called_once()

    def test_freeze_does_not_reset_retry_budget(self):
        vlc = Mock()
        worker = Stream(vlc, OLD, FIRST)
        worker.cancel = Mock()
        worker.cancel.is_set.return_value = False
        worker.cancel.wait.return_value = False
        with patch("playback.Surface") as surface, patch("playback.time.monotonic",
                                                         side_effect=[0, 1, 8, 15]):
            type(surface.return_value).latest = PropertyMock(
                side_effect=[(1, Mock()), (8, Mock()), (8, Mock())])
            self.assertFalse(worker.play())

    def test_cancel_backoff(self):
        worker = Stream(None, OLD, FIRST)
        worker.play = Mock(return_value=False)
        worker.cancel.wait = Mock(return_value=True)
        worker.run()
        worker.play.assert_called_once()
