"""Exercise real decoder threads with four offline inputs and a pause cycle."""
import sys
import time

from tests.smoke_video import Local, QApplication, Window, Camera, Login, load_vlc, STYLE


def smoke():
    app = QApplication([])
    app.setStyleSheet(STYLE)
    cameras = [Camera(f"Demo {i+1}", stream=1+i%2) for i in range(4)]
    viewer = Window(load_vlc(), cameras, factory=Local)
    viewer.show()

    def until(predicate, timeout=4):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            app.processEvents()
            if predicate():
                return
            time.sleep(0.01)
        raise AssertionError([panel.state for panel in viewer.panels])

    try:
        for panel in viewer.panels:
            panel.login = Login("fake", "synthetic")
            panel.restart()
        until(lambda: viewer.count.text() == "4 de 4 en vivo")
        first, second = viewer.panels[:2]
        picture = second.monitor.image.cacheKey()
        first.toggle_pause()
        until(lambda: viewer.count.text() == "3 de 4 en vivo" and not first.worker.is_alive()
              and second.monitor.image.cacheKey() != picture)
        first.toggle_pause()
        until(lambda: viewer.count.text() == "4 de 4 en vivo")
        viewer.toggle_cinema()
        viewer.focus_panel(2)
        app.processEvents()
        viewer.restore()
        app.processEvents()
        assert viewer.grid.count() == 4 and viewer.header.isVisible()
    finally:
        viewer.close()
        for p in viewer.panels:
            if p.worker:
                p.worker.join(8)
                assert not p.worker.is_alive()
        viewer.tick()
        app.processEvents()
    print("OK: 4 flujos, pausa independiente, reanudación, solo video, foco y cierre.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Indicá dos videos locales de ocho segundos o más.")
    smoke()
