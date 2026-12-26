"""Repeat local playback and check player, video and temporary file cleanup on Linux."""
import gc
from pathlib import Path
import resource
import shutil
import sys
import time
from PySide6.QtWidgets import QApplication
from config import Camera
from history import History
from playback import load_vlc
from ui import Window


def run(clip, count):
    app = QApplication([])
    owner = Window(load_vlc(), [Camera("Test", "10.20.0.5")])
    started = time.monotonic()
    for i in range(count):
        dialog = History(owner, owner.panels)
        folder = Path(dialog.cache.name)
        dialog.path = folder / "test.mp4"
        shutil.copyfile(clip, dialog.path)
        dialog.player.open(dialog.path)
        deadline = time.monotonic() + 10
        frames = set()
        while len(frames) < 15 and time.monotonic() < deadline:
            app.processEvents()
            image = dialog.player.monitor.image
            if image is not None:
                frames.add(image.cacheKey())
            time.sleep(.01)
        assert len(frames) >= 15
        dialog.reject()
        assert not folder.exists() and dialog.player.player is None
        dialog.deleteLater()
        from PySide6.QtCore import QEvent
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        del dialog, image
        gc.collect()
        rss = next(l for l in Path("/proc/self/status").read_text().splitlines() if l.startswith("VmRSS:"))
        print(i+1, round(time.monotonic()-started,1), int(rss.split()[1])/1024,
              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, flush=True)
    owner.close()


if __name__ == "__main__":
    run(sys.argv[1], int(sys.argv[2]))
