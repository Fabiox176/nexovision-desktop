"""Run from app/ using python -m tests.smoke_video clip-a.mp4 clip-b.mp4."""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from config import Camera, Login
from playback import Stream, load_vlc
from ui import Window, STYLE


class Local(Stream):
    def media(self, instance):
        return instance.media_new_path(str(Path(sys.argv[self.camera.stream]).resolve()))

    def options(self):
        return super().options() + ["--aout=dummy"] + (["--no-xlib"] if sys.platform == "linux" else [])


def smoke():
    app = QApplication([])
    app.setStyleSheet(STYLE)
    w = Window(load_vlc(), [Camera("Prueba A", stream=1), Camera("Prueba B", stream=2)], factory=Local)
    w.show()
    for p in w.panels:
        p.login = Login("fake", "synthetic")
        p.restart()
    try:
        start = time.monotonic()
        distinct = [set(), set()]
        while time.monotonic() - start < 4:
            app.processEvents()
            for p in w.panels:
                if p.monitor.image is not None:
                    distinct[p.index].add(p.monitor.image.cacheKey())
            if all(len(s) > 8 for s in distinct):
                break
            time.sleep(0.015)
        assert all(len(s) > 8 for s in distinct), [p.state for p in w.panels]
        assert w.panels[0].monitor.image.width() == 1920
        assert w.panels[1].monitor.image.width() == 640
        assert w.count.text() == "2 de 2 en vivo"
        w.focus_panel(1)
        app.processEvents()
        w.restore()
        print("OK: dos fuentes locales en simultáneo y ampliación.")
    finally:
        w.close()
        for p in w.panels:
            p.worker.join(8)
            assert not p.worker.is_alive()
        w.tick()
        app.processEvents()


if __name__ == "__main__":
    smoke()
