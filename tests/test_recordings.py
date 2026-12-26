"""Tapo recordings with a synthetic device and ephemeral storage."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import json
import subprocess
import tempfile
from types import SimpleNamespace
import time
import unittest
from unittest.mock import patch
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox
import recordings as v
from history import History, eligible
from tests.test_audit import FakeWorker
from ui import Window
from config import Camera, Vault, Login
from unittest.mock import Mock
import shutil

START = 1700000000
DATA = [{"event": {"startTime": str(START), "endTime": str(START+5)}}]


class Simulated:
    busy = False
    playerID = "testing"
    logger = SimpleNamespace(debugLog=lambda *a: None)
    def getRecordings(self, day):
        return DATA
    def getTimeCorrection(self):
        return 0
    def getAudioConfig(self):
        return {}
    def getUserID(self):
        return 1
    def getMediaSession(self, kind):
        return self
    def set_window_size(self, size):
        pass
    async def __aenter__(self):
        return self
    async def __aexit__(self,*a):
        pass
    async def transceive(self,payload):
        request = json.loads(payload)["params"]["download"]
        assert request["start_time"] == str(START) and request["end_time"] == str(START+5)
        if self.busy:
            yield SimpleNamespace(mimetype="application/json",plaintext=b'{"type":"response","params":{"error_code":-52405}}')
            return
        yield SimpleNamespace(mimetype="video/mp2t",plaintext=self.video,audioPayload=b"",audioPayloadType=None)
        yield SimpleNamespace(mimetype="application/json",plaintext=b'{"type":"notification","params":{"event_type":"stream_status","status":"finished"}}')
    def close(self):
        pass


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_network(self):
        for addr in ("127.0.0.1", "10.0.0.4:80", "172.32.0.3", "localhost", "8.8.8.8", "https://10.42.0.5", "::1", ""):
            self.assertFalse(v.valid_host(addr))
        self.assertTrue(v.valid_host("10.42.0.5"))

    def test_intervals(self):
        self.assertEqual(v.clips(DATA*2+[{"startTime":START-12,"endTime":START-1}]),
                         [(START,START+5),(START-12,START-1)])
        self.assertEqual(v.clips([]), [])
        with self.assertRaises(v.Issue):
            v.clips([{"bad": {"startTime": 123}}])

    def test_redact(self):
        t = v.Task("10.42.0.5","never_print_me","20260101",None)
        with patch.object(v,"Tapo",side_effect=Exception("never_print_me")):
            t.run()
        self.assertFalse(t.secret)
        self.assertTrue(t.error.startswith("AUTH-01"))
        self.assertNotIn("never_print_me",t.error)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/'keep.mp4'
            dest.write_bytes(b'test')
            with self.assertRaises(v.Issue):
                v.download(Simulated(),(START,START+5),dest,print)
            self.assertEqual(dest.read_bytes(),b'test')

    @unittest.skipUnless(shutil.which("ffprobe") and shutil.which("ffmpeg"), "requires FFmpeg")
    def test_limit_and_busy(self):
        sim = Simulated()
        sim.busy = True
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/"new.mp4"
            for times,code in [((START,START+181),"SD-04"),((START,START+5),"SD-06")]:
                with self.assertRaisesRegex(v.Issue,code):
                    v.download(sim,times,dest,lambda _:None)
            self.assertFalse(list(Path(d).iterdir()))

    @unittest.skipUnless(shutil.which("ffprobe"), "needs ffprobe")
    def test_invalid_mp4(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'broken.mp4'
            f.write_bytes(b"garbage"*100)
            with self.assertRaisesRegex(v.Issue,'MP4-03'):
                v.check_mp4(f)

    def test_split(self):
        rows = v.clips([{"startTime":START,"endTime":START+361}])
        self.assertEqual([b-a for a,b in reversed(rows)], [180,180,1])
        self.assertEqual(rows[-1][0], START)
        self.assertEqual(rows[0][1], START+361)

    def test_scoped_login(self):
        a,b = Camera("A","10.0.2.1"), Camera("B","10.0.2.2")
        self.assertNotEqual(v.RecordingVault().key(0,a),Vault().key(0,a))
        self.assertNotEqual(v.RecordingVault().key(0,a),v.RecordingVault().key(0,b))
        with self.assertRaises(ValueError):
            v.RecordingVault().key(0,Camera("C","10.0.2.3",profile="hik"))

    def test_visibility(self):
        owner=Window(None,[Camera("A","10.0.2.1"),Camera("B","10.0.2.2",profile="hik"),Camera("C")])
        self.assertEqual([eligible(p) for p in owner.panels],[True,False,False])
        owner.close()

    def wait(self, dialog):
        start=time.monotonic()
        while dialog.worker is not None:
            self.app.processEvents()
            self.assertLess(time.monotonic()-start,15)
            time.sleep(.01)

    def test_session_switch(self):
        owner=Window(None,[Camera("A","10.0.2.1"),Camera("B","10.0.2.2")],factory=FakeWorker)
        w=History(owner, owner.panels)
        w.vault=Mock()
        panel=owner.panels[0]
        panel.login=Login("fake","example")
        panel.restart()
        w.password.setText("dummy")
        w.remember.setChecked(True)
        with patch.object(v,"Tapo",return_value=Simulated()),patch.object(
                QMessageBox,"exec",return_value=QMessageBox.StandardButton.Yes):
            w.query_btn.click()
            self.wait(w)
        self.assertEqual(w.password.text(),"")
        self.assertTrue(panel.paused)
        self.assertEqual(w.vault.write.call_count,1)
        self.assertEqual(w.listing.count(),1)
        self.assertEqual(w.timeline.index,0)
        w.day.setDate(w.day.date().addDays(-1))
        self.assertFalse(w.fetch.isEnabled())
        w.pick.setCurrentIndex(1)
        self.assertIsNone(w.camera)
        self.assertFalse(panel.paused)
        self.assertFalse(w.remember.isChecked())
        self.assertFalse(w.export_btn.isEnabled())
        w.reject()
        panel.worker.running=False
        owner.close()

    def test_abort_credentials(self):
        owner=Window(None,[Camera("A","10.0.2.1")])
        w=History(owner, owner.panels)
        w.vault=Mock()
        w.vault.read.return_value = Login("admin","example")
        with patch.object(v,"Tapo") as device, patch.object(
                QMessageBox,"exec",return_value=QMessageBox.StandardButton.No):
            w.saved.click()
            device.assert_not_called()
        self.assertFalse(w.password.text())
        w.reject()
        owner.close()

    @unittest.skipUnless(os.environ.get("NV_MEDIA_TEST")=="1","requires FFmpeg and LibVLC")
    def test_recording_to_player(self):
        from playback import load_vlc
        import history
        simulator=Simulated()
        simulator.video=subprocess.check_output(["ffmpeg","-loglevel","error","-f","lavfi","-i",
            "testsrc2=size=640x360:rate=15","-f","lavfi","-i","sine=frequency=440:sample_rate=44100",
            "-t","5","-c:a","aac","-c:v","libx264","-f","mpegts","pipe:1"])
        owner=Window(load_vlc(),[Camera("A","10.0.2.1")])
        w=History(owner, owner.panels)
        w.show()
        w.camera=simulator
        w.query()
        self.wait(w)
        w.fetch.click()
        self.wait(w)
        self.assertTrue(w.path,w.status.text())
        path=w.path
        self.assertTrue(path.exists())
        for n in range(220):
            self.app.processEvents()
            time.sleep(.01)
            if w.player.monitor.image is not None and w.player.player.audio_get_track_count()>0:
                break
        self.assertIsNotNone(w.player.monitor.image)
        self.assertGreater(w.player.player.audio_get_track_count(),0)
        w.player.rate.setCurrentIndex(2)
        self.assertEqual(w.player.player.get_rate(),2.0)
        w.player.mute.click()
        self.assertTrue(w.player.mute.isChecked())
        w.player.volume.setValue(30)
        w.player.play.click()
        time.sleep(.15)
        self.assertEqual(w.player.player.get_state(),owner.vlc.State.Paused)
        w.player.rate.setCurrentIndex(0)
        self.assertEqual(w.player.player.get_rate(),0.5)
        w.player.toggle()
        w.player.seek.setSliderPosition(500)
        w.player.jump()
        # LibVLC updates reported playback time asynchronously after a seek.
        deadline = time.monotonic()+1.2
        while w.player.player.get_time()<2000 and time.monotonic()<deadline:
            self.app.processEvents()
            time.sleep(.035)
        self.assertGreaterEqual(w.player.player.get_time(),2000)
        with tempfile.TemporaryDirectory() as folder:
            dest=Path(folder)/"Copia de prueba.mp4"
            with patch.object(history.QFileDialog,"getSaveFileName",return_value=(str(dest),"")):
                w.export_btn.click()
                self.assertEqual(dest.read_bytes(),path.read_bytes())
                dest.write_bytes(b"keep")
                w.export_btn.click()
                self.assertEqual(dest.read_bytes(),b"keep")
        w.reject()
        self.assertFalse(path.exists())
        owner.close()

    def test_retire_last_tapo_login(self):
        old = Camera("A","10.0.2.1")
        vault = v.RecordingVault()
        with patch.object(vault, "forget") as forget:
            vault.retire(old, [Camera("B",old.ip,port=8554)])
            forget.assert_not_called()
            vault.retire(old, [Camera("B",old.ip,profile="hik")])
            forget.assert_called_once_with(0,old)

    def test_retire_only_after_profile_saved(self):
        owner = Window(None,[Camera("A","10.0.2.1"), Camera("B","10.0.2.2")])
        owner.recording_vault = Mock()
        original = owner.cameras[0]
        with patch("config.save",side_effect=OSError),patch.object(QMessageBox,"warning"):
            owner.remove(owner.panels[0])
        owner.recording_vault.retire.assert_not_called()
        with patch("config.save"):
            owner.remove(owner.panels[0])
        owner.recording_vault.retire.assert_called_once_with(original,owner.cameras)
        owner.close()

    def test_oversized_history(self):
        with self.assertRaisesRegex(v.Issue,"SD-03"):
            v.clips(DATA*10001)

    def test_failing_session_restores_live_and_clears_secret(self):
        owner = Window(None,[Camera("A","10.0.2.1")],factory=FakeWorker)
        w = History(owner,owner.panels)
        w.vault = Mock()
        panel = owner.panels[0]
        panel.login = Login("mock","test")
        panel.restart()
        panel.worker.running = False
        w.password.setText("secret-example")
        w.remember.setChecked(True)
        device = Mock()
        device.getRecordings.side_effect = TimeoutError("secret-example")
        with patch.object(v,"Tapo",return_value=device),patch.object(
                QMessageBox,"exec",return_value=QMessageBox.StandardButton.Yes):
            w.query_btn.click()
            self.wait(w)
        self.assertFalse(panel.paused)
        self.assertTrue(panel.worker.running)
        self.assertFalse(w.password.text())
        self.assertIn("RED-01",w.status.text())
        self.assertNotIn("secret-example",w.status.text())
        device.close.assert_called_once()
        w.vault.write.assert_not_called()
        w.reject()
        panel.worker.running = False
        owner.close()

    def test_interrupted_transfer_discards_partial_file(self):
        owner = Window(None,[Camera("A","10.0.2.1")])
        w = History(owner,owner.panels)
        w.camera = Simulated()
        w.query()
        self.wait(w)

        async def interrupted(camera, interval, correction, folder, notify):
            (folder/"evento.mp4").write_bytes(b"partial")
            raise TimeoutError()

        with patch.object(v, "receive", interrupted):
            w.fetch.click()
            self.wait(w)
        self.assertFalse(list(Path(w.cache.name).iterdir()))
        self.assertIsNone(w.camera)
        self.assertFalse(w.export_btn.isEnabled())
        self.assertTrue(w.query_btn.isEnabled())
        w.reject()
        owner.close()

    def test_preserve_manual_pause(self):
        owner = Window(None,[Camera("A","10.0.2.1")],factory=FakeWorker)
        w = History(owner,owner.panels)
        panel = owner.panels[0]
        panel.login = Login("mock","test")
        panel.paused = True
        w.password.setText("dummy")
        with patch.object(v,"Tapo",return_value=Simulated()),patch.object(
                QMessageBox,"exec",return_value=QMessageBox.StandardButton.Yes):
            w.query_btn.click()
            self.wait(w)
        w.reject()
        self.assertTrue(panel.paused)
        self.assertIsNone(panel.worker)
        owner.close()
