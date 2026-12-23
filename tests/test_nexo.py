"""Device-free tests for multi-vendor profiles, discovery and localization."""
import os
import unittest
from unittest.mock import patch, Mock
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from config import Anonymous, Camera, Login, Vault, validate
import discovery
import language
from playback import Stream
from sources import split_rtsp
from ui import Access, Window

IP = "10.44.0.9"


class Sources(unittest.TestCase):
    def test_recorders(self):
        for profile, expected in [("hik", "/Streaming/Channels/702"),
                                  ("dahua", "/cam/realmonitor?channel=7&subtype=1"),
                                  ("reolink", "/Preview_07_sub")]:
            cam = Camera("X", IP, profile=profile, stream=2, channel=7, port=8554)
            self.assertEqual(cam.url, f"rtsp://{IP}:8554" + expected)
            validate([cam, replace(cam, channel=8)])
            with self.assertRaises(ValueError):
                validate([cam, replace(cam, stream=1)])

    def test_limits(self):
        for fields in [dict(port=True), dict(port=0), dict(port=65536), dict(channel=2),
                       dict(profile="hik", channel=257), dict(profile="dahua", channel=0),
                       dict(anonymous=True, remember=True), dict(profile="unknown")]:
            with self.assertRaises(ValueError):
                Camera("A", IP, **fields)

    def test_custom(self):
        self.assertEqual(split_rtsp(f"rtsp://{IP}/live?ch=3"), (IP, 554, "/live?ch=3"))
        cam = Camera("X", IP, profile="custom", path="/ch1/live", port=8554)
        self.assertEqual(cam.url, f"rtsp://{IP}:8554/ch1/live")

    def test_reject_secret_and_external_paths(self):
        for value in ["rtsp://user:example@10.44.0.9/live", "rtsp://10.44.0.9/live?token=demo",
                      "rtsp://example.com/live", "rtsp://10.44.0.9/live#x", "rtsp://10.44.0.9:0",
                      "rtsp://10.44.0.9/live\n", "http://10.44.0.9/live", "rtsp://10.44.0.9/../x"]:
            with self.assertRaises(ValueError):
                split_rtsp(value)

    def test_port_scoped_credential_and_migration(self):
        cam = Camera("A", IP)
        self.assertNotEqual(Vault().key(0, cam), Vault().key(0, replace(cam, port=8554)))
        self.assertEqual(Vault("TapoVision").key(0, cam), "TapoVision/Cam1/" + IP)

    def test_anonymous_media(self):
        media = Stream(None, Camera("A", IP, anonymous=True), Anonymous()).media(Mock())
        self.assertNotIn("rtsp-user", str(media.add_option.call_args_list))
        self.assertNotIn("rtsp-pwd", str(media.add_option.call_args_list))


class Discovery(unittest.TestCase):
    packet = f"""<Envelope xmlns:a="{discovery.ADDRESSING}" xmlns:d="{discovery.DISCOVERY}">
    <a:RelatesTo>request</a:RelatesTo><d:ProbeMatch>
    <d:Scopes>onvif://www.onvif.org/name/Cam%20A</d:Scopes>
    <d:XAddrs>http://example.invalid</d:XAddrs></d:ProbeMatch></Envelope>""".encode()

    def test_pairing_uses_sender(self):
        self.assertEqual(discovery.match(self.packet, IP, {"request"}), (IP, "Cam A"))

    def test_reject_noise(self):
        for data in [b"x", b"<!DOCTYPE x>" + self.packet, b" " * 32768 + self.packet,
                     self.packet.replace(b"request", b"other"), b"\x00" + self.packet]:
            self.assertIsNone(discovery.match(data, IP, {"request"}))
        self.assertIsNone(discovery.match(self.packet, "203.0.113.11", {"request"}))

    def test_probe(self):
        doc = discovery.ET.fromstring(discovery.probe("request", "tds:Device"))
        self.assertEqual(doc.findtext(f".//{{{discovery.ADDRESSING}}}MessageID"), "request")


class Views(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_empty_adapter_list(self):
        with patch("discovery.interfaces", return_value=[]):
            dialog = discovery.Discovery(None, language.tr)
            self.assertFalse(dialog.find.isEnabled())
            self.assertFalse(dialog.use.isEnabled())
            dialog.reject()

    def test_switch_language(self):
        with patch("language.QSettings"), patch.object(language, "current", "es"):
            window = Window(None, [Camera("Sala")])
            window.switch_language()
            self.assertEqual(window.panels[0].setup.text(), "Connect")
            self.assertEqual(window.panels[0].title.text(), "Sala")
            window.switch_language()
            self.assertEqual(window.panels[0].setup.text(), "Conectar")
            window.close()

    def test_replacement_host_must_be_confirmed(self):
        form = Access(None, Camera("A", IP, remember=True), Login("test", "example"))
        form.profile.setCurrentIndex(form.profile.findData("custom"))
        form.path.setText("rtsp://10.44.0.8:8554/source")
        form.submit()
        self.assertEqual(form.result(), 0)
        self.assertIsNone(form.existing)
        self.assertFalse(form.user.text())
        self.assertFalse(form.remember.isChecked())
        form.anonymous.setChecked(True)
        form.submit()
        self.assertEqual(form.camera.url, "rtsp://10.44.0.8:8554/source")
        self.assertIsInstance(form.login, Anonymous)

    def test_device_profile_form(self):
        form = Access(None, Camera("A", IP), None)
        form.profile.setCurrentIndex(form.profile.findData("hik"))
        form.channel.setValue(3)
        self.assertEqual(form.path.text(), "/Streaming/Channels/301")
        form.reject()
