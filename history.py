"""Local recording browser. The dialog owns one session and one temporary clip."""
from contextlib import suppress
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import shutil
import tempfile
import time

from PySide6.QtCore import QDate, QTimer, Qt, Signal, QStandardPaths
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import (QDialog, QWidget, QHBoxLayout, QVBoxLayout, QLineEdit, QDateEdit,
    QComboBox, QCheckBox, QMessageBox, QSlider, QFileDialog, QListWidget, QAbstractItemView)
from config import Login
from language import tr
from playback import Surface
from recordings import Task, valid_host
from ui import button, label, Monitor


def clock(stamp):
    return datetime.fromtimestamp(stamp).strftime("%H:%M:%S")


def elapsed(ms):
    minutes, seconds = divmod(max(0, ms) // 1000, 60)
    return f"{minutes:02}:{seconds:02}"


def eligible(panel):
    cam = panel.cam
    return (not panel.removing and cam.enabled and cam.profile == "tapo"
            and not panel.candidate and valid_host(cam.ip))


class DayBar(QWidget):
    selected = Signal(int)

    def __init__(self):
        super().__init__()
        self.spans, self.index = [], -1
        self.setMinimumHeight(56)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tr("Elegí un tramo para ubicar el evento más cercano.",
                           "Click to select the nearest recording."))

    def populate(self, intervals, date):
        self.origin = date.startOfDay().toSecsSinceEpoch()
        length = date.addDays(1).startOfDay().toSecsSinceEpoch() - self.origin
        self.spans = [(max(0,(a-self.origin)/length),min(1,(b-self.origin)/length))
                      for a,b in intervals] if length > 0 else []
        self.index = -1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        w = self.width()-48
        p.fillRect(24, 7, w, 16, QColor("#213044"))
        p.setPen(QColor("#95aac4"))
        for hour in range(0,25,3):
            x = 24+round(w*hour/24)
            p.drawText(x-24,28,48,22,Qt.AlignmentFlag.AlignCenter,f"{hour:02}:00")
        for a,b in self.spans:
            if b > a:
                p.fillRect(24+min(w-2,int(w*a)),8,max(2,round(w*(b-a))),14,QColor("#4ad4bb"))
        if 0 <= self.index < len(self.spans):
            a,b = self.spans[self.index]
            if b > a:
                p.fillRect(22+round(w*(a+b)/2),3,4,24,QColor("#ffcb70"))
        p.end()

    def mousePressEvent(self, event):
        t = (event.position().x()-24)/max(1,self.width()-48)
        distances = [(max(a-t,t-b,0),i) for i,(a,b) in enumerate(self.spans) if b>a]
        if distances:
            self.selected.emit(min(distances)[1])


class ClipPlayer(QWidget):
    failed = Signal()

    def __init__(self, vlc):
        super().__init__()
        self.vlc = vlc
        self.instance = self.player = self.surface = None
        self.finished = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        self.monitor = Monitor()
        self.monitor.message = tr("Elegí una grabación", "Choose a recording")
        self.monitor.toggle.connect(self.toggle)
        layout.addWidget(self.monitor,1)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setRange(0,1000)
        self.seek.sliderReleased.connect(self.jump)
        self.seek.actionTriggered.connect(self.seek_action)
        layout.addWidget(self.seek)
        line = QHBoxLayout()
        layout.addLayout(line)
        self.play = button(tr("Pausa","Pause"), self.toggle)
        self.time = label("00:00 / 00:00","small")
        self.rate = QComboBox()
        for speed in (0.5,1,2,4):
            self.rate.addItem(f"{speed}×",speed)
        self.rate.setCurrentIndex(1)
        self.rate.currentIndexChanged.connect(self.apply_speed)
        self.mute = button(tr("Audio","Audio"), self.apply_volume)
        self.mute.setCheckable(True)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setFixedWidth(86)
        self.volume.setRange(0,100)
        self.volume.setValue(65)
        self.volume.valueChanged.connect(self.apply_volume)
        for item in (self.play,self.time,self.rate,self.mute,self.volume):
            line.addWidget(item)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.stop()

    def stop(self):
        self.timer.stop()
        if self.player is not None:
            self.player.stop()
            self.player.release()
        if self.instance is not None:
            self.instance.release()
        self.player = self.instance = self.surface = None
        self.monitor.image = None
        self.monitor.update()
        self.seek.setValue(0)
        self.time.setText("00:00 / 00:00")
        for item in (self.seek,self.play,self.rate,self.mute,self.volume):
            item.setEnabled(False)

    def open(self, path):
        self.stop()
        self.instance = self.vlc.Instance("--no-video-title-show","--no-metadata-network-access","--quiet")
        self.player = self.instance.media_player_new()
        media = self.instance.media_new_path(str(path))
        self.player.set_media(media)
        media.release()
        self.surface = Surface(self.vlc,self.player,(1280,720))
        self.begin()
        self.timer.start(45)
        for item in (self.seek,self.play,self.rate,self.mute,self.volume):
            item.setEnabled(True)

    def begin(self):
        self.finished = self.applied = False
        self.started = time.monotonic()
        if self.player.play() == -1:
            raise RuntimeError("VLC")
        self.apply_volume()
        self.apply_speed()
        self.play.setText(tr("Pausa","Pause"))

    def apply_volume(self):
        if self.player:
            self.player.audio_set_volume(self.volume.value())
            self.player.audio_set_mute(self.mute.isChecked())
        self.mute.setText(tr("Activar","Unmute") if self.mute.isChecked() else tr("Silenciar","Mute"))

    def apply_speed(self):
        if self.player and self.player.set_rate(float(self.rate.currentData())) == -1:
            if self.rate.currentIndex()!=1:
                self.rate.setCurrentIndex(1)

    def toggle(self):
        if not self.player:
            return
        if self.finished:
            self.player.stop()
            try:
                self.begin()
            except Exception:
                self.stop()
                self.failed.emit()
        else:
            paused = self.player.get_state()==self.vlc.State.Paused
            self.player.set_pause(0 if paused else 1)

    def seek_action(self, action):
        if not self.seek.isSliderDown():
            self.jump()

    def jump(self):
        if self.player and not self.finished:
            self.player.set_position(self.seek.sliderPosition()/1000.0)

    def tick(self):
        if not self.player or self.finished:
            return
        state = self.player.get_state()
        if state == self.vlc.State.Error or (not self.surface.latest and time.monotonic()-self.started>15):
            self.stop()
            self.failed.emit()
            return
        if state == self.vlc.State.Playing and not self.applied:
            self.apply_volume()
            self.apply_speed()
            self.applied = True
        if self.surface.latest:
            self.monitor.image = self.surface.latest[1]
            self.monitor.update()
        self.finished = state == self.vlc.State.Ended
        total = max(0,self.player.get_length())
        pos = total if self.finished else max(0,self.player.get_time())
        if not self.seek.isSliderDown():
            self.seek.setValue(int(pos*1000/max(1,total)))
        self.time.setText(elapsed(pos)+" / "+elapsed(total))
        self.play.setText(tr("Repetir","Replay") if self.finished else
                          tr("Seguir","Resume") if state == self.vlc.State.Paused else tr("Pausa","Pause"))


class History(QDialog):
    def __init__(self, owner, panels, selected=None):
        super().__init__(owner)
        self.setWindowTitle(tr("Grabaciones · NexoVision","Recordings · NexoVision"))
        self.resize(1080,655)
        self.vault = owner.recording_vault
        self.worker = self.camera = self.path = self.paused_by_us = None
        self.intervals = []
        self.cache = tempfile.TemporaryDirectory(prefix="NexoVision-",ignore_cleanup_errors=True)
        self.panels = panels
        box = QVBoxLayout(self)
        box.setContentsMargins(22,18,22,18)
        box.setSpacing(12)
        title = QHBoxLayout()
        title.addWidget(label(tr("Grabaciones","Recordings"),"brand"))
        title.addWidget(label("  /  TAPO    ·    microSD","id"))
        title.addStretch()
        title.addWidget(button(tr("Volver al vivo","Back to live"),self.reject))
        box.addLayout(title)
        form = QHBoxLayout()
        self.pick = QComboBox()
        for panel in panels:
            self.pick.addItem(panel.cam.name+"  ·  "+panel.cam.ip)
        if selected in panels:
            self.pick.setCurrentIndex(panels.index(selected))
        self.day = QDateEdit(QDate.currentDate().addDays(-1))
        self.day.setDisplayFormat("dd/MM/yyyy")
        self.day.setMaximumDate(QDate.currentDate())
        self.day.setCalendarPopup(True)
        self.day.setMinimumWidth(143)
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText(tr("Contraseña de TP-Link ID","TP-Link ID password"))
        self.remember = QCheckBox(tr("Recordar en Windows","Remember in Windows"))
        self.query_btn = button(tr("Consultar","Search"),self.query,True)
        for item in (self.pick,self.day,self.password,self.remember,self.query_btn):
            form.addWidget(item)
        form.setStretch(2,1)
        box.addLayout(form)
        notes = QHBoxLayout()
        notes.addWidget(label(tr("Acceso local con PyTapo, biblioteca no oficial. Verificá la IP en Tapo antes de acceder.",
                                 "Local access via unofficial PyTapo. Check the IP in the Tapo app before connecting."),"small"),1)
        self.saved = button(tr("Usar guardada","Use saved"),self.use_saved)
        self.forget = button(tr("Olvidar","Forget"),self.erase)
        self.disconnect_btn = button(tr("Desconectar","Disconnect"),self.disconnect)
        for item in (self.saved,self.forget,self.disconnect_btn):
            notes.addWidget(item)
        box.addLayout(notes)
        body = QHBoxLayout()
        body.setSpacing(16)
        side = QVBoxLayout()
        self.summary = label(tr("Eventos · hora local","Events · local time"),"name")
        side.addWidget(self.summary)
        self.listing = QListWidget()
        self.listing.setFixedWidth(270)
        self.listing.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        side.addWidget(self.listing,1)
        self.fetch = button(tr("Reproducir evento","Play event"),self.retrieve,True)
        side.addWidget(self.fetch)
        body.addLayout(side)
        self.player = ClipPlayer(owner.vlc)
        self.player.failed.connect(self.play_failed)
        body.addWidget(self.player,1)
        box.addLayout(body,1)
        self.timeline = DayBar()
        box.addWidget(self.timeline)
        bottom = QHBoxLayout()
        self.status = label("", "sub")
        self.status.setWordWrap(True)
        bottom.addWidget(self.status,1)
        self.export_btn = button(tr("Exportar MP4","Export MP4"),self.export)
        bottom.addWidget(self.export_btn)
        box.addLayout(bottom)
        self.setStyleSheet("""
        QDateEdit,QListWidget { background:#101925; border:1px solid #304057; border-radius:7px; padding:7px; }
        QListWidget::item { padding:9px 5px; border-bottom:1px solid #1c2a3a; }
        QListWidget::item:selected { background:#17413f; color:#86f5df; }
        QSlider::groove:horizontal { height:5px; background:#2a3a4f; }
        QSlider::sub-page:horizontal { background:#59dfc6; }
        QSlider::handle:horizontal { width:13px; margin:-5px 0; border-radius:6px; background:#98f1df; }
        QCalendarWidget QAbstractItemView { background:#152235; color:white; selection-background-color:#08675d; }
        """)
        self.pick.currentIndexChanged.connect(self.disconnect)
        self.day.dateChanged.connect(self.clear_day)
        self.listing.currentRowChanged.connect(self.select)
        self.listing.itemDoubleClicked.connect(self.retrieve)
        self.timeline.selected.connect(self.listing.setCurrentRow)
        for b in self.findChildren(type(self.fetch)):
            b.setAutoDefault(False)
        self.password.returnPressed.connect(self.query)
        self.clear_day()

    @property
    def panel(self):
        return self.panels[self.pick.currentIndex()]

    @property
    def cam(self):
        return replace(self.panel.cam,remember=True)

    def controls(self):
        idle = self.worker is None
        for item in (self.pick,self.day,self.listing,self.timeline,self.query_btn):
            item.setEnabled(idle)
        for item in (self.password,self.remember,self.saved):
            item.setEnabled(idle and self.camera is None)
        self.disconnect_btn.setEnabled(idle and self.camera is not None)
        self.forget.setEnabled(idle)
        self.fetch.setEnabled(idle and self.listing.currentRow()>=0)
        self.export_btn.setEnabled(idle and self.path is not None)

    def release_clip(self):
        self.player.stop()
        if self.path:
            with suppress(OSError):
                self.path.unlink(missing_ok=True)
        self.path = None

    def clear_day(self):
        self.release_clip()
        self.intervals = []
        self.listing.clear()
        self.timeline.populate([],self.day.date())
        self.summary.setText(tr("Eventos · hora local","Events · local time"))
        self.status.setText(tr("Consultá una fecha con actividad. La hora corresponde a tu PC.",
                               "Search a day with activity. Times follow your PC clock."))
        self.controls()

    def select(self,i):
        self.release_clip()
        self.timeline.index = i
        self.timeline.update()
        if i>=0:
            self.status.setText(tr("Reproducir descarga solo el tramo elegido en una carpeta temporal.",
                                   "Play downloads only this segment to a temporary folder."))
        self.controls()

    def disconnect(self):
        self.clear_day()
        self.password.clear()
        self.remember.setChecked(False)
        if self.camera is not None:
            with suppress(Exception):
                self.camera.close()
        self.camera = None
        if self.paused_by_us is not None:
            self.paused_by_us.restart()
            self.paused_by_us = None
        self.controls()

    def erase(self):
        cam = self.cam
        self.disconnect()
        try:
            self.vault.forget(0,cam)
            self.status.setText(tr("Acceso de grabaciones eliminado para esta IP.","Recording login removed for this IP."))
        except Exception:
            self.status.setText(tr("No se pudo eliminar el acceso.","Could not remove login."))

    def use_saved(self):
        try:
            login = self.vault.read(0,self.cam)
        except Exception:
            login = None
        if login:
            self.query(login.password)
        else:
            self.status.setText(tr("No se encontró una contraseña guardada para esta IP.","No saved password for this IP."))

    def query(self, saved=None):
        if self.worker:
            return
        secret = saved if isinstance(saved,str) else self.password.text()
        panel = self.panel
        if self.camera is None:
            if not secret:
                self.status.setText(tr("Ingresá la contraseña de TP-Link ID o usá la guardada.",
                                       "Enter your TP-Link ID password or use the saved one."))
                return
            question = QMessageBox(self)
            question.setTextFormat(Qt.TextFormat.PlainText)
            question.setWindowTitle("TP-Link ID")
            question.setText(tr(f"¿Confirmás que {self.cam.ip} es tu Tapo? Se pausará su video en vivo.",
                                f"Confirm that {self.cam.ip} is your Tapo. Its live stream will pause."))
            question.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            question.setDefaultButton(QMessageBox.StandardButton.No)
            self.password.clear()
            if question.exec()!=QMessageBox.StandardButton.Yes:
                return
            if panel.login and not panel.paused:
                panel.toggle_pause()
                self.paused_by_us = panel
        self.clear_day()
        self.start_job(Task(self.cam.ip,secret,self.day.date().toString("yyyyMMdd"),self.camera,
                            remember=self.remember.isChecked() and not saved))

    def retrieve(self,*args):
        i = self.listing.currentRow()
        if self.worker or i < 0:
            return
        self.release_clip()
        dest = Path(self.cache.name)/f"clip-{time.monotonic_ns()}.mp4"
        self.start_job(Task(self.cam.ip,"","",self.camera,self.intervals[i],dest))

    def start_job(self, job):
        self.worker = job
        self.controls()
        self.progress("fetch" if job.interval else "list")
        job.progress.connect(self.progress)
        job.finished.connect(self.completed)
        job.start()

    def progress(self,key):
        self.status.setText({"list":tr("Consultando la microSD…","Reading microSD…"),
                             "fetch":tr("Recibiendo el tramo elegido…","Getting the selected segment…"),
                             "convert":tr("Preparando MP4…","Preparing MP4…")}[key])

    def completed(self):
        job,self.worker = self.worker,None
        self.camera,job.camera = job.camera,None
        if job.error:
            # Retire the session on transport failure. Permit a fresh login
            # without leaving the panel paused or carrying stale state.
            if not job.interval or job.error in ("RED-01", "MP4-05"):
                self.disconnect()
            msg = {"AUTH-01": tr("Comprobá la IP y tu cuenta Tapo.","Check the IP and your Tapo account."),
                   "SD-05": tr("Evento muy reciente. Esperá un minuto.","Recent event. Wait a minute."),
                   "SD-06": tr("Cámara ocupada. Cerrá otras reproducciones.","Camera busy. Close other playback."),
                   "SD-03": tr("Formato de historial desconocido.","Unknown recording format.")}
            self.status.setText(job.error+" · "+msg.get(job.error,tr("Revisá la conexión y el acceso a la microSD.",
                                                                       "Check connectivity and microSD access.")))
        elif job.interval:
            self.path = job.dest
            self.status.setText(tr("Copia temporal. Exportá para conservarla.","Temporary copy. Export to keep it."))
            try:
                self.player.open(job.dest)
            except Exception:
                self.player.stop()
                self.play_failed()
        else:
            self.intervals = job.result
            self.timeline.populate(self.intervals,self.day.date())
            for a,b in self.intervals:
                self.listing.addItem(f"{clock(a)}  –  {clock(b)}    ·    {elapsed((b-a)*1000)}")
            self.summary.setText(tr(f"{len(self.intervals)} tramos · hora PC",f"{len(self.intervals)} segments · PC time"))
            if self.intervals:
                self.listing.setCurrentRow(0)
            else:
                self.status.setText(tr("Sin grabaciones en esta fecha.","No recordings for this date."))
            if job.verified:
                try:
                    self.vault.write(0,self.cam,Login("admin",job.verified))
                except Exception:
                    self.status.setText(tr("Conectado. Windows no guardó la clave.","Connected. Windows could not save the password."))
                finally:
                    job.verified = ""
        job.deleteLater()
        self.controls()

    def play_failed(self):
        self.status.setText(tr("No se pudo reproducir. Podés exportar el MP4.","Playback failed. You can export the MP4."))

    def export(self):
        if not self.path:
            return
        start = self.intervals[self.listing.currentRow()][0]
        videos = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MoviesLocation)
        default = Path(videos)/datetime.fromtimestamp(start).strftime("NexoVision-%Y%m%d-%H%M%S.mp4")
        name,_ = QFileDialog.getSaveFileName(self,tr("Exportar como archivo nuevo","Export to a new file"),
                                              str(default),"MP4 (*.mp4)")
        if not name:
            return
        out = Path(name if name.lower().endswith(".mp4") else name+".mp4")
        try:
            with self.path.open("rb") as src,out.open("xb") as dst:
                try:
                    shutil.copyfileobj(src,dst)
                    dst.flush()
                except OSError:
                    dst.close()
                    out.unlink(missing_ok=True)
                    raise
            self.status.setText(tr("MP4 exportado.","MP4 exported."))
        except OSError:
            self.status.setText(tr("Elegí un nombre nuevo y comprobá los permisos.","Choose a new name and check permissions."))

    def done(self, result):
        if self.worker:
            self.status.setText(tr("Esperá a que termine la operación.","Wait for the operation to finish."))
            return
        self.disconnect()
        self.cache.cleanup()
        super().done(result)
