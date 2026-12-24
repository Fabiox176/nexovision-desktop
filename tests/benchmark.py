"""Timed Linux playback check using two independent decoders of one local video."""
import sys
import time

from tests.smoke_video import Local, QApplication, Window, Camera, Login, load_vlc


def measure():
    import resource  # Linux only. Kept outside imports for Windows test discovery.

    if len(sys.argv) not in (2, 3):
        raise SystemExit("Indicá un video local y, opcionalmente, la duración de la prueba en segundos.")
    duration = int(sys.argv[2]) if len(sys.argv) == 3 else 5
    if duration < 5:
        raise ValueError("Mínimo de cinco segundos.")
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
        last_change = [start, start]
        worst_gap = [0.0, 0.0]
        while time.monotonic() - start < duration:
            app.processEvents()
            for panel in w.panels:
                if panel.monitor.image is not None:
                    key = panel.monitor.image.cacheKey()
                    if last[panel.index] != key:
                        last[panel.index] = key
                        counts[panel.index] += 1
                        last_change[panel.index] = time.monotonic()
                gap = time.monotonic() - last_change[panel.index]
                worst_gap[panel.index] = max(worst_gap[panel.index], gap)
                if gap > 5:
                    raise RuntimeError("El video dejó de avanzar.")
            time.sleep(0.009)
        if min(counts) < 2:
            raise RuntimeError("La prueba requiere dos paneles con video en movimiento.")
        print("seconds:", duration, "max_gap_seconds:", [round(g, 3) for g in worst_gap],
              "frames:", counts, "cpu_seconds:", round(time.process_time() - cpu, 2),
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
