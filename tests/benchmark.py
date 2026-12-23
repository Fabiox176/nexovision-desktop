"""Five-second Linux comparison using two independent decoders of one local video."""
import sys
import time

from tests.smoke_video import Local, QApplication, Window, Camera, Login, load_vlc


def measure():
    import resource  # Linux only. Kept outside imports for Windows test discovery.

    if len(sys.argv) != 2:
        raise SystemExit("Indicá un archivo local de al menos ocho segundos.")
    app = QApplication([])
    w = Window(load_vlc(), [Camera("A"), Camera("B")], factory=Local)
    w.show()
    last, counts = [0, 0], [0, 0]
    try:
        for panel in w.panels:
            panel.login = Login("fake", "test")
            panel.restart()
        start = time.monotonic()
        cpu = time.process_time()
        while time.monotonic() - start < 5:
            app.processEvents()
            for panel in w.panels:
                if panel.monitor.image is not None:
                    key = panel.monitor.image.cacheKey()
                    if last[panel.index] != key:
                        last[panel.index] = key
                        counts[panel.index] += 1
            time.sleep(0.009)
        if min(counts) < 2:
            raise RuntimeError("La prueba requiere dos paneles con video en movimiento.")
        print("frames:", counts, "cpu_seconds:", round(time.process_time() - cpu, 2),
              "rss_peak_mib:", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1))
    finally:
        w.close()
        for panel in w.panels:
            if panel.worker:
                panel.worker.join(8)
                assert not panel.worker.is_alive()
        w.tick()


if __name__ == "__main__":
    measure()
