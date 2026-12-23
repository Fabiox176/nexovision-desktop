"""Offline guide shared by the application and the repository."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import QDialog, QComboBox, QTextBrowser, QVBoxLayout, QPushButton

import language
from language import tr

DOCS = Path(__file__).resolve().parent / "docs"
FILES = {"es": "camaras.md", "en": "cameras.md"}
TOPICS = ("start", "tapo", "hik", "hilook", "dahua", "reolink", "custom", "onvif")


def chapters(locale):
    content = (DOCS / FILES[locale]).read_text(encoding="utf-8")
    parts = content.split("\n## ")[1:]
    if len(parts) != len(TOPICS):
        raise ValueError("Incomplete guide")
    return dict(zip(TOPICS, (part.strip().split("\n", 1) for part in parts)))


class Guide(QDialog):
    def __init__(self, parent, profile="start"):
        super().__init__(parent)
        self.setWindowTitle(tr("Guía por marca", "Device guide") + " · NexoVision")
        self.resize(610, 500)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        self.selector = QComboBox()
        self.selector.setAccessibleName(tr("Marca o tema", "Brand or topic"))
        layout.addWidget(self.selector)
        self.body = QTextBrowser()
        self.body.setStyleSheet("QTextBrowser { background:#101925; border:1px solid #304057;"
                                "border-radius:8px; padding:12px; font-size:15px; }")
        self.body.setOpenExternalLinks(True)
        layout.addWidget(self.body)
        close = QPushButton(tr("Cerrar", "Close"))
        close.clicked.connect(self.accept)
        layout.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        try:
            self.sections = chapters(language.current)
        except (ValueError, OSError):
            self.selector.hide()
            self.body.setPlainText(tr("Falta la guía. Volvé a extraer el paquete completo.",
                                      "Guide missing. Please extract the full package again."))
            return
        for key, (title, _) in self.sections.items():
            self.selector.addItem(title, key)
        self.selector.setCurrentIndex(max(0, self.selector.findData(profile)))
        self.selector.currentIndexChanged.connect(self.show_topic)
        self.show_topic()

    def show_topic(self):
        title, body = self.sections[self.selector.currentData()]
        document = QTextDocument()
        document.setDefaultFont(self.body.font())
        document.setMarkdown(f"## {title}\n\n{body}")
        # Qt hard-codes a dark blue link color when importing Markdown.
        markup = document.toHtml().replace("#0000ff", "#69ecd4")
        self.body.setHtml(markup.replace("</head>", "<style>li {margin-bottom:7px}</style></head>"))
        self.body.verticalScrollBar().setValue(0)


def open_guide(parent, topic="start"):
    dialog = Guide(parent, topic)
    dialog.exec()
    dialog.deleteLater()
