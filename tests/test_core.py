import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
import config
import playback
from config import Camera, Login, Vault
from ui import Window, Access, STYLE

CAM = Camera("Entrada", "10.10.0.11", 1, True)
B = Camera("Patio", "10.10.0.12", 2)
LOGIN = Login("sintetico", "ejemplo@?#:é")


class ConfigTests(unittest.TestCase):
    def test_routes(self):
        self.assertEqual(CAM.url, "rtsp://10.10.0.11:554/stream1")
        self.assertEqual(B.url, "rtsp://10.10.0.12:554/stream2")
        self.assertNotIn(LOGIN.password, repr(LOGIN))

    def test_bad_host_or_stream(self):
        for ip in ("localhost", "10.2.3.4/evil", "203.0.113.20", "127.0.0.1", "10.0.1.4@host"):
            with self.assertRaises(ValueError):
                Camera("A", ip)
        with self.assertRaises(ValueError):
            Camera("A", CAM.ip, 3)

    def test_preferences(self):
        with tempfile.TemporaryDirectory() as folder:
            prefs, seed = (Path(folder) / n for n in ("prefs", "seed"))
            self.assertFalse(config.load(prefs, seed)[0].ip)
            config.save([B, Camera("Dos")], seed)
            self.assertEqual(config.load(prefs, seed)[0], B)
            config.save([CAM, B], prefs)
            self.assertEqual(config.load(prefs, seed), [CAM, B])
            self.assertNotIn("password", prefs.read_text(encoding="utf8"))
            prefs.write_text("[]")
            with self.assertRaises(ValueError):
                config.load(prefs, seed)

    def test_vault(self):
        api = Mock()
        with patch.dict(sys.modules, win32cred=api):
            vault = Vault()
            self.assertIsNone(vault.read(0, B))
            api.CredRead.assert_not_called()
            vault.write(0, CAM, LOGIN)
            api.CredRead.return_value = api.CredWrite.call_args.args[0]
            self.assertEqual(vault.read(0, CAM), LOGIN)
            self.assertNotEqual(vault.target(0, CAM.ip), vault.target(0, B.ip))
            vault.forget(0, CAM)
            api.CredDelete.assert_called_once()

    def test_auth_kept_out_of_url(self):
        engine = Mock()
        player = playback.Stream(None, CAM, LOGIN)
        media = player.media(engine)
        engine.media_new_location.assert_called_once_with(CAM.url)
        media.add_option.assert_any_call(":rtsp-pwd=" + LOGIN.password)
        self.assertNotIn(LOGIN.password, str(player.options()))

    def test_retry_limit(self):
        worker = playback.Stream(None, CAM, LOGIN)
        worker.play = Mock(return_value=False)
        with patch.object(playback, "RETRIES", (0, 0, 0)):
            worker.run()
        self.assertEqual(worker.play.call_count, 4)
        self.assertEqual(worker.view, ("Sin señal", None))

    def test_recovery_after_drop(self):
        worker = playback.Stream(None, CAM, LOGIN)
        def last():
            worker.cancel.set()
            return True
        worker.play = Mock(side_effect=[False, True, False, False, False])
        with patch.object(playback, "RETRIES", (0,)):
            worker.run()
        self.assertEqual(worker.play.call_count, 3)
        worker.play = last
        worker.run()
        self.assertTrue(worker.cancel.is_set())


class Panels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(STYLE)

    def setUp(self):
        self.w = Window(None, [CAM, B], vault=Mock())
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        self.w.close()
        self.app.processEvents()

    def test_focus(self):
        self.w.panels[0].monitor.toggle.emit()
        self.assertTrue(self.w.panels[1].isHidden())
        self.w.restore()
        self.assertFalse(self.w.panels[1].isHidden())

    def test_credentials_cleared_on_ip_edit(self):
        d = Access(self.w, CAM, LOGIN)
        d.password.setText("dummy")
        d.ip.setText(B.ip)
        d.ip.textEdited.emit(B.ip)
        self.assertEqual(d.password.text(), "")
        self.assertFalse(d.remember.isChecked())
        d.submit()
        self.assertFalse(d.result())

    def test_snapshot(self):
        p = self.w.panels[0]
        frame = QImage(30, 30, QImage.Format.Format_RGB32)
        frame.fill(Qt.GlobalColor.green)
        p.render("En vivo", frame)
        self.assertTrue(p.photo.isEnabled())
        with tempfile.TemporaryDirectory() as d:
            dest = str(Path(d) / "image.png")
            with patch("ui.QFileDialog.getSaveFileName", return_value=(dest, "")):
                p.snapshot()
            self.assertEqual(QImage(dest).size(), frame.size())
        p.render("Sin señal", None)
        self.assertFalse(p.photo.isEnabled())

    def test_independent_mute(self):
        p, other = self.w.panels
        p.worker = Mock(muted=True)
        p.audio.setChecked(True)
        p.sound()
        self.assertFalse(p.worker.muted)
        self.assertFalse(other.audio.isChecked())
        p.worker = None
