"""Desktop UI. Each visible slot owns a worker and an immutable saved identity."""
from datetime import datetime
import time

from PySide6.QtCore import Qt, QTimer, Signal, QRectF, QSize
from PySide6.QtGui import QPainter, QPen, QColor, QIcon, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QWidget, QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QLineEdit,
    QComboBox, QSpinBox, QCheckBox, QMessageBox, QFileDialog, QSizePolicy, QFrame, QGridLayout, QMenu
)
import config
import language
from language import tr
from discovery import Discovery
from guide import open_guide
from sources import PROFILES, RECORDERS, route, split_rtsp
from config import Camera, Login, Vault
from playback import Stream
from visual import STYLE, artwork, icon


def tool(kind, title, slot, text="", primary=False):
    control = button(text, slot, primary)
    if not primary:
        control.setObjectName("plain")
    control.setProperty("tooltipKey", title)
    control.setToolTip(tr(title))
    control.setAccessibleName(tr(title))
    control.setIconSize(QSize(18, 18))
    control.setIcon(icon(kind, "#062d2b" if primary else "#bdcde0"))
    return control


def label(text, kind="sub"):
    obj = QLabel(text)
    obj.setTextFormat(Qt.TextFormat.PlainText)
    obj.setObjectName(kind)
    return obj


def button(text, slot, primary=False):
    obj = QPushButton(tr(text))
    if primary:
        obj.setObjectName("primary")
    obj.clicked.connect(slot)
    obj.setCursor(Qt.CursorShape.PointingHandCursor)
    return obj


def row(parent, pad=0):
    box = QHBoxLayout()
    box.setContentsMargins(pad, 0, pad, 0)
    box.setSpacing(9)
    parent.addLayout(box)
    return box


class Access(QDialog):
    def __init__(self, parent, cam, login):
        super().__init__(parent)
        self.existing = None if isinstance(login, config.Anonymous) else login
        self.original = cam
        self.setWindowTitle(tr("Acceso local", "Local connection"))
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(21, 18, 21, 18)
        layout.setSpacing(8)
        head = row(layout)
        head.addWidget(label(tr("Configurar cámara"), "brand"))
        head.addStretch()
        self.help_button = button(tr("Guía", "Guide"), self.show_guide)
        self.help_button.setAutoDefault(False)
        head.addWidget(self.help_button)
        self.guide_shortcut = QShortcut(QKeySequence("F1"), self)
        self.guide_shortcut.activated.connect(self.show_guide)
        self.detect = button(tr("Buscar ONVIF", "Find ONVIF"), self.discover)
        self.detect.setAutoDefault(False)
        head.addWidget(self.detect)
        fields = QGridLayout()
        fields.setHorizontalSpacing(12)
        fields.setVerticalSpacing(6)
        layout.addLayout(fields)

        def add(r, c, title, obj, width=1):
            caption = label(title)
            caption.setBuddy(obj)
            obj.setAccessibleName(title)
            fields.addWidget(caption, r*2, c, 1, width)
            fields.addWidget(obj, r*2+1, c, 1, width)

        self.name = QLineEdit(cam.name)
        self.name.setMaxLength(28)
        self.profile = QComboBox()
        for code, title in PROFILES.items():
            self.profile.addItem(title if code != "custom" else tr("RTSP personalizado", "Custom RTSP"), code)
        self.profile.setCurrentIndex(self.profile.findData(cam.profile))
        self.ip = QLineEdit(cam.ip)
        self.ip.setPlaceholderText(tr("IPv4 privada", "Private IPv4"))
        self.port, self.channel = QSpinBox(), QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(cam.port)
        self.channel.setRange(1, 256)
        self.channel.setValue(cam.channel)
        self.quality = QComboBox()
        self.quality.addItems([tr("Alta · principal", "High · main"), tr("Liviana · secundaria", "Low · sub")])
        self.quality.setCurrentIndex(cam.stream - 1)
        add(0, 0, tr("Nombre", "Name"), self.name)
        add(0, 1, tr("Perfil del equipo", "Device profile"), self.profile)
        add(1, 0, tr("Dirección IP", "IP address"), self.ip)
        add(1, 1, tr("Puerto RTSP", "RTSP port"), self.port)
        add(2, 0, tr("Canal del grabador", "Recorder channel"), self.channel)
        add(2, 1, tr("Calidad de video", "Video quality"), self.quality)
        self.path = QLineEdit(cam.path)
        self.path.setMaxLength(384)
        self.path.setPlaceholderText(tr("/ruta o rtsp://IP:puerto/ruta", "/path or rtsp://IP:port/path"))
        add(3, 0, tr("Ruta RTSP sin claves ni tokens", "RTSP path without passwords or tokens"), self.path, 2)
        self.user = QLineEdit(self.existing.user if self.existing else "")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText(tr("Vacío para mantener la actual", "Leave blank to keep current")
                                         if self.existing else tr("Clave del equipo", "Device password"))
        add(4, 0, tr("Usuario", "Username"), self.user)
        add(4, 1, tr("Contraseña", "Password"), self.password)
        self.anonymous = QCheckBox(tr("Sin autenticación", "No authentication"))
        self.anonymous.setChecked(cam.anonymous)
        self.remember = QCheckBox(tr("Recordar en Windows", "Remember in Windows"))
        self.remember.setChecked(cam.remember)
        flags = row(layout)
        flags.addWidget(self.anonymous)
        flags.addWidget(self.remember)
        self.notice = label("")
        self.notice.setWordWrap(True)
        self.notice.setStyleSheet("color:#ffbb83")
        layout.addWidget(self.notice)
        bar = row(layout)
        bar.addStretch()
        cancel = button(tr("Cancelar"), self.reject)
        cancel.setAutoDefault(False)
        bar.addWidget(cancel)
        connect = button(tr("Conectar"), self.submit, True)
        connect.setDefault(True)
        bar.addWidget(connect)
        self.ip.textEdited.connect(self.clear_login)
        self.port.valueChanged.connect(self.clear_login)
        self.profile.currentIndexChanged.connect(self.refresh)
        self.channel.valueChanged.connect(self.refresh)
        self.quality.currentIndexChanged.connect(self.refresh)
        self.anonymous.toggled.connect(self.auth_mode)
        self.refresh()
        self.auth_mode()
        (self.ip if not cam.ip else self.password if self.existing else self.user).setFocus()

    def refresh(self, *_):
        code = self.profile.currentData()
        self.channel.setEnabled(code in RECORDERS)
        custom = code == "custom"
        self.path.setReadOnly(not custom)
        if not custom:
            self.path.setText(route(code, self.channel.value(), self.quality.currentIndex()+1, ""))
            self.path.setStyleSheet("color:#9cb2ca;")
        else:
            self.path.setStyleSheet("")
        self.notice.setText(tr("La ruta define el flujo. La calidad ajusta el tamaño de salida.",
                               "The path selects the stream. Quality sets the output size.") if custom else "")

    def auth_mode(self):
        enabled = not self.anonymous.isChecked()
        for obj in (self.user, self.password, self.remember):
            obj.setEnabled(enabled)
        if not enabled:
            self.clear_login()

    def show_guide(self):
        open_guide(self, self.profile.currentData())

    def discover(self):
        dialog = Discovery(self, tr)
        if dialog.exec():
            ip = dialog.selected_ip()
            if ip and ip != self.ip.text():
                self.clear_login()
                self.ip.setText(ip)
        dialog.deleteLater()

    def clear_login(self, *_):
        self.existing = None
        self.password.setPlaceholderText(tr("Clave del equipo", "Device password"))
        self.user.clear()
        self.password.clear()
        self.remember.setChecked(False)

    def submit(self):
        code = self.profile.currentData()
        path = self.path.text().strip() if code == "custom" else ""
        ip, port = self.ip.text().strip(), self.port.value()
        channel = self.channel.value() if code in RECORDERS else 1
        try:
            if path.lower().startswith("rtsp://"):
                host, number, path = split_rtsp(path)
                if (host, number) != (ip, port):
                    self.ip.setText(host)
                    self.port.setValue(number)
                    self.clear_login()
                    self.path.setText(path)
                    self.notice.setText(tr("Dirección actualizada. Verificala y volvé a confirmar.",
                                           "Address updated. Verify it and confirm again."))
                    return
                self.path.setText(path)
            self.camera = Camera(self.name.text().strip(), ip, self.quality.currentIndex()+1,
                                 self.remember.isChecked(), True, code, port, channel,
                                 path, self.anonymous.isChecked())
            if not self.camera.ip:
                raise ValueError()
        except ValueError:
            self.notice.setText(tr("Revisá el nombre, la IPv4 privada y la ruta sin datos de acceso.",
                                   "Check the name, private IPv4 and path without credentials."))
            return
        try:
            user = self.user.text().strip()
            if self.camera.anonymous:
                self.login = config.Anonymous()
            elif (not self.password.text() and self.existing and user == self.existing.user
                  and self.camera.endpoint == self.original.endpoint):
                self.login = self.existing
            else:
                self.login = Login(user, self.password.text())
        except ValueError:
            self.notice.setText(tr("Completá el usuario y la contraseña.", "Enter the username and password."))
            return
        self.accept()


class Monitor(QWidget):
    toggle = Signal()

    def __init__(self):
        super().__init__()
        self.image = None
        self.message = ""
        self.setMinimumSize(260, 155)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logo = artwork("video", 34, "#6bdac8")

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle.emit()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#080e16"))
        if self.image is not None:
            size = self.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
            target = QRectF(0, 0, size.width(), size.height())
            target.moveCenter(self.rect().center())
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(target, self.image)
        else:
            center = self.rect().center()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(QColor("#13212e"), 1))
            for x in range(center.x() % 32, self.width(), 32):
                for y in range(center.y() % 32, self.height(), 32):
                    painter.drawPoint(x, y)
            painter.setBrush(QColor("#10282e"))
            painter.setPen(QPen(QColor("#1e4649"), 1))
            painter.drawEllipse(center.x()-31, center.y()-47, 62, 62)
            painter.drawPixmap(center.x()-17, center.y()-33, self.logo)
            painter.setPen(QColor("#aabbd1"))
            painter.drawText(self.rect().translated(0, 39), Qt.AlignmentFlag.AlignCenter, self.message)
        painter.end()


class Panel(QFrame):
    def __init__(self, owner, index):
        super().__init__()
        self.setObjectName("panel")
        self.owner, self.index = owner, index
        self.worker = self.login = None
        self.pending = False
        self.candidate = None
        self.needs_save = False
        self.state = ""
        self.paused = self.removing = False
        self.started = None
        self.retries = 0
        self.frame_count = 0
        self.sample_time = time.monotonic()
        self.fps = 0.0
        self.head = QWidget()
        self.head.setObjectName("clear")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        head = QHBoxLayout(self.head)
        head.setContentsMargins(15, 10, 10, 10)
        head.setSpacing(11)
        head.addWidget(label(f"{index+1:02}", "id"))
        self.title = label("", "name")
        self.title.setMinimumWidth(25)
        self.title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        head.addWidget(self.title, 1)
        self.status = label("")
        head.addWidget(self.status)
        self.more = tool("menu", "Más opciones", self.options)
        head.addWidget(self.more)
        layout.addWidget(self.head)
        self.monitor = Monitor()
        self.monitor.toggle.connect(lambda: owner.focus_panel(index))
        layout.addWidget(self.monitor, 1)
        self.bottom = QWidget()
        self.bottom.setObjectName("clear")
        controls = QHBoxLayout(self.bottom)
        controls.setContentsMargins(10, 9, 10, 9)
        controls.setSpacing(5)
        self.audio = tool("mute", "Activar o silenciar audio", self.sound)
        self.audio.setCheckable(True)
        self.photo = tool("photo", "Guardar captura PNG", self.snapshot)
        self.retry = tool("refresh", "Reconectar", self.restart)
        self.hold = tool("pause", "Pausar cámara", self.toggle_pause)
        self.setup = button("Conectar", self.configure)
        self.setup.setMinimumWidth(106)
        self.expand = tool("full", "Ampliar o restaurar", lambda: owner.focus_panel(index))
        self.quality = label("", "small")
        for b in (self.audio, self.photo, self.hold, self.retry):
            controls.addWidget(b)
        controls.addStretch()
        controls.addWidget(self.quality)
        controls.addSpacing(6)
        controls.addWidget(self.setup)
        controls.addWidget(self.expand)
        layout.addWidget(self.bottom)
        self.refresh_name()
        self.render("Sin configurar", None)

    def options(self):
        menu = QMenu(self)
        menu.addAction(tr("Configurar cámara"), self.configure)
        if self.cam.profile == "tapo" and self.cam.ip:
            menu.addAction(tr("Grabaciones", "Recordings"), lambda: self.owner.history(self))
        details = menu.addAction(tr("Diagnóstico"), self.diagnose)
        details.setEnabled(not self.removing)
        menu.addSeparator()
        remove = menu.addAction(tr("Quitar cámara"), self.confirm_remove)
        remove.setEnabled(len(self.owner.active()) > 1)
        menu.exec(self.more.mapToGlobal(self.more.rect().bottomLeft()))
        menu.deleteLater()

    def diagnose(self):
        elapsed = int(time.monotonic() - self.started) if self.started else 0
        message = QMessageBox(self)
        message.setWindowTitle(tr("Diagnóstico", "Diagnostics") + f" · {self.index + 1}")
        message.setTextFormat(Qt.TextFormat.PlainText)
        message.setText(f"{tr(self.state)}    /    RTSP · TCP {self.cam.port}")
        message.setInformativeText(
            f"{PROFILES[self.cam.profile]}    /    {tr('Canal', 'Channel')} {self.cam.channel}\n"
            f"{tr('Cuadros visibles por segundo','Displayed frames per second')}     {self.fps:.1f}\n"
            f"{tr('Tiempo con imagen','Live duration')}     {elapsed // 60} min {elapsed % 60} s\n"
            f"{tr('Reintentos','Retries')}     {self.retries}\n\n" +
            tr("Si falta imagen, verificá el perfil, el puerto y la cuenta del equipo.",
               "If there is no video, check the profile, port and login."))
        message.exec()

    def confirm_remove(self):
        if len(self.owner.active()) < 2:
            return
        if QMessageBox.question(
                self, tr("Quitar cámara"),
                tr(f"¿Quitar el panel {self.index+1} y borrar su acceso guardado de este perfil? "
                "La cámara seguirá configurada en el equipo.",
                   f"Remove panel {self.index+1} and its saved login? The device will not be changed."),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.owner.remove(self)

    def toggle_pause(self):
        if not self.login or self.removing:
            return
        if self.paused:
            self.restart()
            return
        self.paused = True
        self.pending = False
        self.silence()
        if self.worker:
            self.worker.cancel.set()
        self.render("En pausa", None)

    def silence(self):
        self.audio.setChecked(False)
        self.sound()

    @property
    def cam(self):
        return self.candidate or self.owner.cameras[self.index]

    def refresh_name(self):
        self.title.setText(self.cam.name)
        self.title.setToolTip(self.cam.ip)

    def configure(self):
        dialog = Access(self, self.cam, self.login)
        if not dialog.exec():
            dialog.deleteLater()
            return
        new, login = dialog.camera, dialog.login
        dialog.password.clear()
        dialog.deleteLater()
        if self.owner.duplicate(self.index, new):
            QMessageBox.warning(self, tr("Fuente repetida", "Duplicate source"), tr("Ese canal ya está en otro panel.", "That channel is already in another panel."))
            return
        self.connect_to(new, login)

    def connect_to(self, new, login):
        self.candidate = new
        self.needs_save = True
        self.refresh_name()
        self.login = login
        self.restart()

    def restart(self):
        if self.owner.closing or self.removing:
            return
        if not self.login:
            self.configure()
            return
        self.paused = False
        if self.worker and self.worker.is_alive():
            self.worker.cancel.set()
            self.pending = True
            self.render("Desconectando", None)
            return
        self.pending = False
        self.silence()
        self.retries = 0
        self.worker = self.owner.factory(self.owner.vlc, self.cam, self.login)
        self.render("Conectando", None)
        self.worker.start()

    def sound(self):
        self.audio.setIcon(icon("audio" if self.audio.isChecked() else "mute"))
        if self.worker:
            self.worker.muted = not self.audio.isChecked()

    def snapshot(self):
        image = self.monitor.image
        if image is None:
            return
        name = datetime.now().strftime(f"camara-{self.index+1}-%Y%m%d-%H%M%S.png")
        path, _ = QFileDialog.getSaveFileName(self, tr("Guardar captura"), name, "PNG (*.png)")
        if path and not image.save(path, "PNG"):
            QMessageBox.warning(self, tr("Captura"), tr("No se pudo guardar la imagen."))

    def tick(self):
        if self.paused or self.removing:
            return
        self.sample(time.monotonic())
        if self.pending:
            if not self.worker.is_alive():
                self.restart()
        elif self.worker:
            state, image = self.worker.view
            self.render(state, image)
            if (self.needs_save and state == "En vivo" and image is not None
                    and not image.isNull() and self.worker.camera == self.candidate
                    and self.worker.login is self.login and not self.owner.closing):
                # Clear before any modal dialog can re-enter tick().
                self.needs_save = False
                prior = self.owner.cameras[self.index]
                warning = config.persist_verified(self.owner.cameras, self.index,
                                                  self.candidate, self.login, self.owner.vault)
                if self.owner.cameras[self.index] is self.candidate:
                    self.candidate = None
                    self.owner.retire_recording_login(prior)
                if warning:
                    QMessageBox.warning(self, tr("Preferencias"), warning)

    def render(self, state, image):
        if image is not None and image.isNull():
            image = None
            state = "Conectando"
        if self.state == state and self.monitor.image is image:
            return
        live = image is not None
        if self.state != state or live != (self.monitor.image is not None):
            if state.startswith("Reintento") and not self.state.startswith("Reintento"):
                self.retries += 1
            self.state = state
            self.started = time.monotonic() if live else None
            self.sample_time = time.monotonic()
            self.frame_count = self.fps = 0
            empty = state in ("Sin configurar", "Listo para conectar", "En pausa")
            fg, bg = (("#72ecd0", "#123a36") if live else
                      ("#b6c9dd", "#223246") if empty else ("#ffca91", "#392e24"))
            self.status.setStyleSheet(f"color:{fg};background:{bg};font-size:12px;"
                                      "font-weight:600;border-radius:10px;padding:4px 10px;")
            self.status.setText("●  " + tr(state))
            self.setup.setText(tr("Conectar" if not self.login else "Configurar"))
            self.setup.setObjectName("primary" if not self.login else "plain")
            self.setup.setIcon(QIcon())
            self.setup.style().unpolish(self.setup)
            self.setup.style().polish(self.setup)
            self.audio.setEnabled(live)
            self.photo.setEnabled(live)
            self.hold.setEnabled(bool(self.login) and not self.removing)
            self.hold.setIcon(icon("play" if self.paused else "pause"))
            action = "Reanudar cámara" if self.paused else "Pausar cámara"
            self.hold.setToolTip(tr(action))
            self.hold.setAccessibleName(tr(action))
            self.retry.setEnabled(bool(self.login) and not self.pending and not self.paused)
            self.quality.setText(tr("Alta" if self.cam.stream == 1 else "Liviana") if live else "")
            self.monitor.message = tr({
                "Sin configurar": "Conectá una cámara de tu red",
                "Listo para conectar": "Ingresá la cuenta de cámara",
                "Sin señal": "Revisá la conexión y la cuenta del dispositivo",
                "En pausa": "Conexión en pausa",
            }.get(state, state))
        if live:
            self.frame_count += 1
        self.monitor.image = image
        self.monitor.update()

    def sample(self, now):
        if self.started and now - self.sample_time >= 1:
            self.fps = self.frame_count / (now - self.sample_time)
            self.frame_count = 0
            self.sample_time = now

    def resizeEvent(self, event):
        self.quality.setVisible(event.size().width() >= 460)
        self.retry.setVisible(event.size().width() >= 355)
        super().resizeEvent(event)


class Window(QWidget):
    def __init__(self, vlc, cameras, vault=None, factory=Stream):
        super().__init__()
        self.vlc, self.cameras = vlc, cameras
        self.vault, self.factory = vault or Vault(), factory
        from recordings import RecordingVault
        self.recording_vault = RecordingVault()
        self.focused = None
        self.cinema = self.closing = False
        self.retiring = []
        self.setWindowIcon(QIcon(artwork("mark", 128)))
        self.setWindowTitle(f"NexoVision Desktop · {config.VERSION}")
        self.resize(1210, 555 if len(cameras) <= 2 else 820)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.header = QWidget()
        self.header.setObjectName("bar")
        top = QHBoxLayout(self.header)
        top.setContentsMargins(21, 13, 20, 13)
        top.setSpacing(12)
        logo = QLabel()
        logo.setPixmap(artwork("mark", 36))
        top.addWidget(logo)
        top.addWidget(label("NexoVision", "brand"))
        top.addSpacing(14)
        self.count = label("", "count")
        top.addWidget(self.count)
        top.addStretch()
        self.clock = label("", "clock")
        top.addWidget(self.clock)
        top.addSpacing(12)
        self.help_button = button(tr("Guía", "Guide"), lambda: open_guide(self))
        self.help_button.setToolTip("F1")
        self.recordings = button(tr("Grabaciones", "Recordings"), lambda: self.history())
        top.addWidget(self.recordings)
        top.addWidget(self.help_button)
        self.guide_shortcut = QShortcut(QKeySequence("F1"), self)
        self.guide_shortcut.activated.connect(lambda: open_guide(self))
        self.lang = button("EN" if language.current == "es" else "ES", self.switch_language)
        self.lang.setToolTip("English / Español")
        top.addWidget(self.lang)
        self.mute = tool("mute", "Silenciar todas las cámaras (M)", self.silence_all)
        self.full = tool("full", "Solo video (F11)", self.toggle_cinema)
        self.add = tool("add", "Agregar una cámara", self.add_camera, "Agregar cámara", True)
        for control in (self.mute, self.full, self.add):
            top.addWidget(control)
        layout.addWidget(self.header)
        self.grid = QGridLayout()
        layout.addLayout(self.grid, 1)
        self.panels = [Panel(self, i) for i in range(len(cameras))]
        self.footer = QWidget()
        foot = QHBoxLayout(self.footer)
        foot.setContentsMargins(22, 0, 22, 14)
        foot.setSpacing(8)
        net = QLabel()
        net.setPixmap(artwork("net", 16, "#7cafa9"))
        foot.addWidget(net)
        self.local = label(tr("Red local"), "small")
        foot.addWidget(self.local)
        foot.addStretch()
        self.tip = label("Doble clic para ampliar    ·    F11 solo video    ·    Esc para volver", "small")
        foot.addWidget(self.tip)
        foot.addStretch()
        foot.addWidget(label(f"v{config.VERSION}", "small"))
        layout.addWidget(self.footer)
        for key, fn in (("Esc", self.restore), ("F11", self.toggle_cinema), ("M", self.silence_all)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(fn)
        self.reflow()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(40)
        self.tick()

    def history(self, selected=None):
        from history import History, eligible
        panels = [p for p in self.active() if eligible(p)]
        if not panels or (selected and selected not in panels):
            QMessageBox.information(self, tr("Grabaciones","Recordings"),
                tr("Configurá y verificá una cámara con el perfil TP-Link Tapo.",
                   "Configure and verify a camera using the TP-Link Tapo profile."))
            return
        view = History(self, panels, selected)
        view.exec()
        view.deleteLater()

    def switch_language(self):
        language.toggle()
        self.help_button.setText(tr("Guía", "Guide"))
        self.recordings.setText(tr("Grabaciones", "Recordings"))
        self.lang.setText("EN" if language.current == "es" else "ES")
        self.add.setText(tr("Agregar cámara"))
        self.local.setText(tr("Red local"))
        for obj in self.findChildren(QPushButton):
            key = obj.property("tooltipKey")
            if key:
                obj.setToolTip(tr(key))
                obj.setAccessibleName(tr(key))
        for p in self.active():
            state = p.state
            started, count, fps = p.started, p.retries, p.fps
            p.state = ""
            p.render(state, p.monitor.image)
            p.started, p.retries, p.fps = started, count, fps
        self.reflow()
        self.tick()

    def active(self):
        return [p for p in self.panels if p.cam.enabled and not p.removing]

    def duplicate(self, index, camera):
        return any(p.index != index and camera.source_id in (p.cam.source_id, self.cameras[p.index].source_id)
                   for p in self.active())

    def reflow(self):
        for p in self.panels:
            self.grid.removeWidget(p)
            p.hide()
        gap = 2 if self.cinema else 16
        self.grid.setSpacing(gap)
        self.grid.setContentsMargins(gap, gap, gap, gap)
        self.header.setVisible(not self.cinema and self.focused is None)
        self.footer.setVisible(not self.cinema)
        active = self.active()
        self.add.setEnabled(len(active) < config.MAX_CAMERAS)
        shown = [p for p in active if self.focused is None or self.focused == p.index]
        cols = 2 if len(shown) > 1 else 1
        for n in range(2):
            self.grid.setColumnStretch(n, int(n < cols))
            self.grid.setRowStretch(n, int(n == 0 or len(shown) > 2))
        for n, p in enumerate(shown):
            p.head.setVisible(not self.cinema)
            p.bottom.setVisible(not self.cinema)
            p.expand.setIcon(icon("exit" if self.focused is not None else "full"))
            self.grid.addWidget(p, n // cols, n % cols)
            p.show()
        self.tip.setText(tr("Esc o doble clic para volver" if self.focused is not None else
                         "Doble clic para ampliar    ·    F11 solo video    ·    Esc para volver"))

    def start_saved(self, imported=None):
        for panel in self.active():
            old, source = imported if imported else (self.cameras, self.vault)
            cam = old[panel.index]
            if not cam.ip:
                continue
            panel.render("Listo para conectar", None)
            if cam.anonymous:
                panel.login = config.Anonymous()
                panel.restart()
                continue
            if not cam.remember:
                continue
            try:
                login = source.read(panel.index, cam)
            except Exception:
                panel.render("Revisar credencial", None)
                continue
            if login:
                if imported:
                    panel.connect_to(cam, login)
                else:
                    panel.login = login
                    panel.restart()

    def add_camera(self):
        if self.closing or len(self.active()) >= config.MAX_CAMERAS:
            return
        free = next((p for p in self.panels if not p.cam.enabled), None)
        index = free.index if free else len(self.panels)
        default = Camera(tr(f"Cámara {index+1}", f"Camera {index+1}"), stream=2)
        dialog = Access(self, default, None)
        if not dialog.exec():
            dialog.deleteLater()
            return
        cam, login = dialog.camera, dialog.login
        dialog.password.clear()
        dialog.deleteLater()
        if self.duplicate(index, cam):
            QMessageBox.warning(self, tr("Fuente repetida", "Duplicate source"), tr("Ese canal ya está en otro panel.", "That channel is already in another panel."))
            return
        if free is None:
            self.cameras.append(Camera(default.name, enabled=False))
            free = Panel(self, index)
            self.panels.append(free)
        free.connect_to(cam, login)
        self.reflow()
        if len(self.active()) > 2 and not self.isMaximized():
            self.resize(self.width(), min(self.screen().availableGeometry().height()-64, 830))

    def retire_recording_login(self, old):
        try:
            self.recording_vault.retire(old, self.cameras)
        except Exception:
            QMessageBox.warning(self, tr("Credenciales"), tr(
                "Windows no pudo quitar la clave anterior de grabaciones. Revisá NexoVision/Playback/Tapo en el Administrador de credenciales.",
                "Windows could not remove the old recording login. Check NexoVision/Playback/Tapo in Credential Manager."))

    def remove(self, panel):
        if self.closing or panel not in self.active() or len(self.active()) < 2:
            return
        index = panel.index
        # Keep slot numbers stable. A credential belongs to its slot and host.
        if not any(c.enabled for n, c in enumerate(self.cameras) if n != index):
            QMessageBox.information(self, tr("Cámaras"), tr("Esperá a que la otra cámara reciba imagen.", "Wait for the other camera to show video."))
            return
        old = self.cameras[index]
        blank = Camera(tr(f"Cámara {index+1}", f"Camera {index+1}"), enabled=False)
        updated = self.cameras.copy()
        updated[index] = blank
        try:
            config.save(updated)
        except OSError:
            QMessageBox.warning(self, tr("Cámaras"), tr("No se pudo guardar el cambio. Se conserva el panel.", "Could not save the change. Panel kept."))
            return
        self.cameras[index] = blank
        panel.removing = True
        panel.needs_save = panel.pending = False
        panel.login = panel.candidate = None
        if panel.worker:
            panel.worker.cancel.set()
            self.retiring.append(panel.worker)
        self.grid.removeWidget(panel)
        panel.hide()
        panel.deleteLater()
        self.panels[index] = Panel(self, index)
        self.retire_recording_login(old)
        if self.focused is not None:
            self.restore()
        self.reflow()
        if old.remember:
            try:
                self.vault.forget(index, old)
            except Exception:
                QMessageBox.warning(self, tr("Credenciales"), tr("Se quitó el panel, pero Windows no pudo "
                                    f"borrar el acceso de {config.PROFILE}/Cam{index + 1}.",
                                    f"Panel removed. Delete the saved login for {config.PROFILE}/Cam{index+1} in Windows."))

    def silence_all(self):
        for p in self.active():
            p.silence()

    def focus_panel(self, index):
        if self.focused is not None:
            self.restore()
            return
        if not self.cinema:
            self.was_maximized = self.isMaximized()
        self.focused = index
        self.reflow()
        self.showFullScreen()

    def toggle_cinema(self):
        if self.cinema:
            self.restore()
            return
        if self.focused is None:
            self.was_maximized = self.isMaximized()
        self.cinema = True
        self.reflow()
        self.showFullScreen()

    def restore(self):
        if self.focused is None and not self.cinema:
            return
        self.cinema = False
        self.focused = None
        self.reflow()
        self.showMaximized() if self.was_maximized else self.showNormal()

    def tick(self):
        self.retiring = [w for w in self.retiring if w.is_alive()]
        if self.closing:
            if not self.retiring and not any(p.worker and p.worker.is_alive() for p in self.panels):
                self.close()
            return
        active = self.active()
        for panel in active:
            panel.tick()
        count = sum(p.monitor.image is not None for p in active)
        self.count.setText(tr(f"{count} de {len(active)} en vivo", f"{count} of {len(active)} live"))
        self.clock.setText(datetime.now().strftime("%H:%M:%S"))

    def closeEvent(self, event):
        self.closing = True
        if self.cinema:
            self.restore()
        waiting = bool(self.retiring)
        for panel in self.panels:
            panel.pending = panel.needs_save = False
            panel.render("Desconectando", None)
            if panel.worker and panel.worker.is_alive():
                panel.worker.cancel.set()
                waiting = True
        if waiting:
            self.setEnabled(False)
            self.tip.setText(tr("Cerrando las conexiones…"))
            self.count.setText(tr("Cerrando"))
            event.ignore()
        else:
            self.timer.stop()
