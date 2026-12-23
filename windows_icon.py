"""Render the Qt vector mark into the multi-resolution Windows icon."""
import os
import struct
import sys
from pathlib import Path
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtWidgets import QApplication
from visual import artwork


def write_icon(path):
    sizes = (16, 24, 32, 48, 64, 128, 256)
    entries = []
    data = bytearray()
    for size in sizes:
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        if not artwork("mark", size).save(buf, "PNG"):
            raise RuntimeError("No se pudo generar el icono.")
        png = bytes(buf.data())
        offset = 6 + 16 * len(sizes) + len(data)
        entries.append(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(png), offset))
        data.extend(png)
    path.write_bytes(struct.pack("<HHH", 0, 1, len(sizes)) + b"".join(entries) + data)


if __name__ == "__main__":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication([])
    write_icon(Path(sys.argv[1]))
