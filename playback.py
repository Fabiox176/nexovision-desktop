"""LibVLC 3.x. Decode outside Qt's event loop, keep just the newest frame."""
from contextlib import ExitStack
import ctypes
import os
from pathlib import Path
import sys
import threading
import time
import weakref

from PySide6.QtGui import QImage
from config import Anonymous

_DLL_DIR = None
RETRIES = (3, 8, 20)


def load_vlc():
    global _DLL_DIR
    if sys.platform == "win32":
        import winreg
        candidates = [Path(os.environ["ProgramFiles"]) / "VideoLAN" / "VLC"]
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\VideoLAN\VLC") as key:
                candidates.append(Path(winreg.QueryValueEx(key, "InstallDir")[0]))
        except OSError:
            pass
        runtime = Path(sys.executable).resolve().parent
        if (runtime.name == "runtime" and runtime.parent.name == "deps"
                and Path(__file__).resolve().parent == runtime.parent.parent / "app"):
            candidates = [runtime.parent / "engine"]
        folder = next((p for p in candidates if (p / "libvlc.dll").is_file()
                       and (p / "plugins").is_dir()), None)
        if not folder:
            raise FileNotFoundError("VLC x64")
        _DLL_DIR = os.add_dll_directory(str(folder))
        os.environ["PYTHON_VLC_LIB_PATH"] = str(folder / "libvlc.dll")
        os.environ["PYTHON_VLC_MODULE_PATH"] = str(folder / "plugins")
        os.environ["VLC_PLUGIN_PATH"] = str(folder / "plugins")
    import vlc
    if not vlc.libvlc_get_version().startswith(b"3."):
        raise RuntimeError("Se requiere VLC 3.x")
    return vlc


class Surface:
    def __init__(self, vlc, player, size):
        width, height = size
        pitch = width * 4
        raw = ctypes.create_string_buffer(pitch * height + 32)
        addr = (ctypes.addressof(raw) + 31) & ~31
        self.raw = raw
        # Wrap VLC memory only for the duration of the callback. A single
        # deep copy separates the frame shown by Qt from the next decode.
        pixels = (ctypes.c_ubyte * (pitch * height)).from_address(addr)
        source = QImage(memoryview(pixels), width, height, pitch, QImage.Format.Format_RGB32)
        self.latest = None

        @vlc.CallbackDecorators.VideoLockCb
        def lock(_, planes):
            planes[0] = addr
            return None

        surface = weakref.ref(self)

        @vlc.CallbackDecorators.VideoUnlockCb
        def unlock(_, picture, planes):
            # Copy before LibVLC reuses the aligned buffer, never touch a QWidget here.
            target = surface()
            if target is not None:
                target.latest = (time.monotonic(), source.copy())

        @vlc.CallbackDecorators.VideoDisplayCb
        def display(_, picture):
            pass

        self.callbacks = (lock, unlock, display)
        player.video_set_callbacks(lock, unlock, display, None)
        player.video_set_format("RV32", width, height, pitch)


class Stream(threading.Thread):
    def __init__(self, vlc, camera, login):
        super().__init__()
        self.vlc, self.camera, self.login = vlc, camera, login
        self.cancel = threading.Event()
        self.muted = True
        self.view = ("Conectando", None)

    def run(self):
        failures = 0
        while not self.cancel.is_set():
            self.view = ("Conectando", None)
            try:
                stable = self.play()
            except Exception:
                self.view = ("Error de reproducción", None)
                return
            if self.cancel.is_set():
                return
            if stable:
                failures = 0
            if failures >= len(RETRIES):
                self.view = ("Sin señal", None)
                return
            delay = RETRIES[failures]
            failures += 1
            for seconds in range(delay, 0, -1):
                self.view = (f"Reintento en {seconds} s", None)
                if self.cancel.wait(1):
                    return

    def media(self, instance):
        media = instance.media_new_location(self.camera.url)
        try:
            options = ["rtsp-tcp", "network-caching=550"]
            if not isinstance(self.login, Anonymous):
                options.extend(("rtsp-user=" + self.login.user, "rtsp-pwd=" + self.login.password))
            for opt in options:
                media.add_option(":" + opt)
        except Exception:
            media.release()
            raise
        return media

    def options(self):
        return ["--quiet", "--no-video-title-show", "--no-interact", "--keystore=memory",
                "--avcodec-hw=none"]

    def play(self):
        vlc = self.vlc
        instance = vlc.Instance(*self.options())
        if not instance:
            raise RuntimeError("LibVLC")
        with ExitStack() as cleanup:
            cleanup.callback(instance.release)
            player = instance.media_player_new()
            cleanup.callback(player.release)
            media = self.media(instance)
            cleanup.callback(media.release)
            player.set_media(media)
            size = (1920, 1080) if self.camera.stream == 1 else (640, 360)
            surface = Surface(vlc, player, size)
            cleanup.callback(player.stop)
            cleanup.callback(setattr, self, "view", ("Desconectando", None))
            if self.cancel.is_set() or player.play() == -1:
                return False
            start = time.monotonic()
            first = last = applied = None
            # Request mute immediately and verify once audio is available.
            player.audio_set_mute(self.muted)
            while not self.cancel.wait(0.04):
                state = player.get_state()
                now = time.monotonic()
                if state in (vlc.State.Error, vlc.State.Ended, vlc.State.Stopped):
                    break
                if state == vlc.State.Playing and applied != self.muted:
                    target = self.muted
                    player.audio_set_mute(target)
                    if player.audio_get_mute() == int(target):
                        applied = target
                frame = surface.latest
                if frame is None:
                    if now - start > 15:
                        break
                    continue
                stamp, image = frame
                if first is None:
                    first = stamp
                last = stamp
                if now - stamp > 6:
                    break
                self.view = ("En vivo", image)
            # Time spent waiting for a frozen frame to expire is not live video.
            return first is not None and last - first >= 12
