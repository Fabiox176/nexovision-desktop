"""Vector controls and palette shared by the desktop and the Windows launcher."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

STYLE = """
QWidget { background:#0c1119; color:#edf3fb; font:14px "Segoe UI","DejaVu Sans"; }
QWidget#bar, QFrame#panel { background:#141d29; border:1px solid #283545; border-radius:12px; }
QWidget#bar { background:#101823; border:0; border-bottom:1px solid #253141; border-radius:0; }
QLabel,QCheckBox,QWidget#clear { background:transparent; }
QLabel#brand { font-weight:700; font-size:21px; }
QLabel#name { font-weight:600; font-size:15px; }
QLabel#sub { color:#a0b1c6; font-size:13px; }
QLabel#small { color:#92a7bf; font-size:12px; }
QLabel#id { color:#80e3d4; font: bold 12px "Consolas","DejaVu Sans Mono"; }
QLabel#clock { font:17px "Consolas","DejaVu Sans Mono"; color:#eaf1fc; }
QLabel#count { color:#c6d2e3; font-size:13px; font-weight:500; }
QLineEdit,QSpinBox,QComboBox,QPushButton {
 background:#1c293a; border:1px solid #304057; border-radius:7px; padding:8px 12px; }
QLineEdit,QSpinBox,QComboBox { background:#101925; padding:9px 11px; }
QPushButton { font-weight:500; font-size:13px; }
QPushButton#plain {background:transparent; border:1px solid transparent; padding:6px; color:#c2d2e6;}
QPushButton:hover,QPushButton#plain:hover { background:#25364a; border-color:#354b62; }
QPushButton:disabled,QPushButton#plain:disabled { color:#6c8098; background:transparent; border-color:transparent; }
QPushButton:focus,QPushButton#plain:focus,QLineEdit:focus,QSpinBox:focus,QComboBox:focus { border-color:#50d4c3; }
QPushButton#primary { background:#59dfc6; border-color:#59dfc6; color:#052e29; font-weight:600; }
QPushButton#primary:hover { background:#8cead8; }
QPushButton#primary:disabled { color:#76969a; background:#1d353d; border-color:#26414e; }
QPushButton#plain:checked { color:#8ff2dc; background:#133a38; }
QCheckBox { spacing:8px; }
QCheckBox::indicator { width:14px; height:14px; background:#101925; border:1px solid #7991ad; border-radius:4px; }
QCheckBox::indicator:checked { background:#59dfc6; border:2px solid #2f8e80; width:12px; height:12px; }
QCheckBox::indicator:disabled { background:#1c293a; border-color:#354357; }
QCheckBox:disabled { color:#8393a8; }
QToolTip,QMenu { color:#e5edf6; background:#1b293b; border:1px solid #34455e; padding:5px; }
QMenu::item { padding:8px 25px 8px 10px; }
QMenu::item:selected { background:#314860; }
QMenu::separator { height:1px; background:#354255; margin:4px; }
"""

MARK = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<defs><linearGradient id="a" x2=".95" y2="1"><stop stop-color="#90ffdc"/>
<stop offset="1" stop-color="#15bda8"/></linearGradient></defs>
<rect width="64" height="64" rx="17" fill="url(#a)"/>
<path d="M17 46V17l30 30V18" stroke="#092630" stroke-width="7" stroke-linecap="round"
 stroke-linejoin="round" fill="none"/>
<circle cx="17" cy="46" r="6" fill="#092630"/><circle cx="47" cy="18" r="6" fill="#092630"/>
<circle cx="47" cy="18" r="2.5" fill="#c7fff3"/>
</svg>"""

PATHS = {
    "add": "M12 5v14M5 12h14",
    "full": "M3 9V4h6m6 0h6v5M3 15v5h6m6 0h6v-5",
    "exit": "M9 4v5H3m12-5v5h6M9 20v-5H3m12 5v-5h6",
    "audio": "M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8m3-11q7 7 0 14",
    "mute": "M3 9h4l5-4v14l-5-4H3zM16 9l6 6m0-6-6 6",
    "photo": "M4 7h3l2-3h6l2 3h3q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V9q0-2 2-2zM16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
    "refresh": "M20 10a8 8 0 1 0 0 5M20 4v6h-6",
    "edit": "M3 6h5m5 0h8M3 18h10m5 0h3M3 12h12m5 0h1M8 4v4m8 2v4m-3 2v4",
    "pulse": "M2 12h5l3-8 4 16 3-8h5",
    "menu": "M5 12h.1m6.9 0h.1m6.9 0h.1",
    "video": "M4 6h10q2 0 2 2v8q0 2-2 2H4q-2 0-2-2V8q0-2 2-2zM16 10l6-4v12l-6-4",
    "pause": "M8 5v14M16 5v14",
    "play": "M6 4v16l14-8z",
    "net": "M4 19v-2m5 2v-6m5 6V9m5 10V5",
    "grid": "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
}


def artwork(name, size, color="#bdcde0"):
    if name == "mark":
        svg = MARK
    else:
        stroke = 3.2 if name in ("menu", "pause") else 1.8
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
               f'<path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="{stroke}" '
               'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pix


def icon(name, color="#bdcde0"):
    result = QIcon()
    for size in (18, 24, 36):
        result.addPixmap(artwork(name, size, color))
    return result
